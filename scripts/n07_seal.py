"""Fail-closed reduced mission seal; numerical and device gates stay separate."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from scripts import artifact_json,n07_mission as mission,n07_trace
from scripts.n06_seal import difference


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def payload(path):return read(path/'final-restart.json')['payload']


def physical(p):return p['launch_state']['payload']['runtime']['payload']['state']


def continuation(left,right):
    A=payload(left);B=payload(right);checks={}
    checks['identity']=dict(passed=A['sources']==B['sources'] and A['mission_config']==B['mission_config'] and A['launch_state']['payload']['config']==B['launch_state']['payload']['config'])
    a=physical(A);b=physical(B)
    for key in ('q','v','circuit'):checks[key]=difference(a['drive'][key],b['drive'][key],1e-8)
    checks['clock']=difference(a['drive']['time'],b['drive']['time'],1e-10)
    checks['controller']=dict(passed=A['controller']==B['controller'])
    checks['full_state']=dict(passed=a==b)
    return dict(passed=all(x['passed'] for x in checks.values()),checks=checks)


def peaks(path):
    rows=read(path/'intervals.json');out={}
    for row in rows:
        for key,value in row['accepted_midpoint_diagnostic_peaks'].items():out[key]=max(out.get(key,0.),value)
    return out


def refinement(left,right):
    A=read(left/'summary.json');B=read(right/'summary.json');checks={}
    pa=payload(left);pb=payload(right)
    checks['same_physics']=dict(passed=pa['sources']==pb['sources'] and pa['mission_config']==pb['mission_config'] and A['prehistory']==B['prehistory'])
    ea=A['controller']['events'];eb=B['controller']['events']
    checks['event_order']=dict(passed=[x['kind'] for x in ea]==[x['kind'] for x in eb])
    checks['event_time']=difference([x['time'] for x in ea],[x['time'] for x in eb],1e-4) if checks['event_order']['passed'] else dict(passed=False)
    for key,value in peaks(left).items():
        force=key.endswith('_N');limit=2. if force else .005 if key.endswith('_m_s') else .002
        checks['peak_'+key]=difference(value,peaks(right)[key],limit,.005 if force else 0.)
    for key,limit in (('peak_current_A',.2),('peak_hold_speed_m_s',.005)):
        checks[key]=difference(A['controller']['verification'][key],B['controller']['verification'][key],limit)
    for name in ('preload','settle','lift','stop','brake_transfer','unload','hold','final-restart'):
        filename=name+'.json' if name=='final-restart' else name+'-boundary.json'
        a=physical(read(left/filename)['payload'])['drive'];b=physical(read(right/filename)['payload'])['drive']
        size=len(a['q']);positions=[0,1,2,6,*range(7,size-8),*range(size-8,size-5)];angles=[3,4,5,*range(size-5,size-2)]
        for key,indices,limit in (('q',positions,.002),('v',positions,.005),('q',angles,.005),('v',angles,.005)):
            checks[name+'_'+key+('_angle' if indices==angles else '_position')]=difference(np.array(a[key])[indices],np.array(b[key])[indices],limit)
        checks[name+'_current']=difference(a['circuit'][0],b['circuit'][0],.2)
    return dict(passed=all(x['passed'] for x in checks.values()),checks=checks,
        scope='N-output-v1 boundary states, accepted-step/midpoint peaks and all lifecycle events; not spatial convergence or a proof of every continuous-time extremum')


def engineering(path):
    report=read(path/'summary.json');frames=read(path/'frames.json');p=payload(path);s=physical(p)
    history=report['prehistory'];prefix=read(Path(history['source'])/'frames.json');merged=n07_trace.join_frames(prefix,frames)
    return dict(mission=report['passed'],source_current=report['source_manifest']==mission.sources(),
        from_before_launch=merged[0]['time']==0.,
        overshoot=max(f['person_travel_m'] for f in frames)<=p['mission_config']['lift_m']+.1,
        negligible_projection_work=abs(s['projection_work'])<=1e-6,
        launch_trace_integrity=hashlib.sha256((Path(history['source'])/'frames.json').read_bytes()).hexdigest()==history['frames_sha256'])


def run(nominal,refined,resumes,miss,regression,output):
    if output.exists():raise ValueError('Fresh output required')
    ref=refinement(nominal,refined);cont={str(p):continuation(nominal,p) for p in resumes}
    eng={str(p):engineering(p) for p in (nominal,refined)};tests=read(regression/'summary.json');inhibit=read(miss/'summary.json')
    checks=dict(engineering=all(all(c.values()) for c in eng.values()),refinement=ref['passed'],
        restarts=len(cont)>=2 and all(x['passed'] for x in cont.values()),
        regression=tests['passed'] and all(mission.sources().get(k)==v for k,v in tests['sources'].items() if k in mission.sources()),
        miss=inhibit['passed'] and inhibit['outcome']=='loading_inhibited' and inhibit['source_manifest']==mission.sources())
    result=dict(passed=all(checks.values()),checks=checks,engineering=eng,refinement=ref,continuations=cont,tests=tests['tests'],
        scope='Reduced guided launch-to-lift witness; not free suspension, resolved slack, hardware feasibility or physical validation')
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('nominal','refined','miss','regression','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--resume',type=Path,action='append',required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.nominal,args.refined,args.resume,args.miss,args.regression,args.output)['passed'] else 1)
