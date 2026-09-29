"""Event-state, load-peak and fresh-process continuation checks for N06."""
import argparse,json
from pathlib import Path
import numpy as np
from scripts import artifact_json


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def difference(a,b,absolute,relative=0.):
    aa=np.asarray(a,float);bb=np.asarray(b,float);delta=abs(aa-bb);limit=absolute+relative*np.maximum(abs(aa),abs(bb))
    return dict(passed=bool(np.all(delta<=limit)),maximum_difference=float(np.max(delta)),maximum_normalized_error=float(np.max(delta/limit)))


def refinement(left,right):
    A=read(left/'summary.json');B=read(right/'summary.json');checks={}
    for key in A['peaks']:
        force=key.endswith('_N');velocity=key.endswith('_m_s');limit=2. if force else .005 if velocity else .002
        checks['peak_'+key]=difference(A['peaks'][key],B['peaks'][key],limit,.005 if force else 0.)
    if [r['kind'] for r in A['events']]!=[r['kind'] for r in B['events']]:checks['events']=dict(passed=False,reason='Different lifecycle histories')
    else:checks['events']=difference([r['time'] for r in A['events']],[r['time'] for r in B['events']],1e-4)
    for filename in ('launch_exit-boundary.json','receiver_plane-boundary.json','keeper-boundary.json','final-restart.json'):
        a=read(left/filename)['payload']['runtime']['payload']['state']['drive'];b=read(right/filename)['payload']['runtime']['payload']['state']['drive']
        # Spatial node/body positions and material length, not rotor angle units.
        cells=read(left/'config.json')['input']['cable']['cells'];size=len(a['q'])
        positions=[0,1,2,6,*range(7,7+3*cells),*range(size-8,size-5)]
        checks[filename+'_position']=difference(np.array(a['q'])[positions],np.array(b['q'])[positions],.002)
        checks[filename+'_velocity']=difference(np.array(a['v'])[positions],np.array(b['v'])[positions],.005)
        checks[filename+'_current']=difference(a['circuit'][0],b['circuit'][0],.2)
    return dict(passed=all(x['passed'] for x in checks.values()),checks=checks,
        scope='N-output-v1 event-boundary states and accepted-step/midpoint peaks. No claim of mesh-converged cable shape or all continuous-time extrema.')


def continuation(left,right):
    a=read(left/'final-restart.json')['payload'];b=read(right/'final-restart.json')['payload']
    if a['sources']!=b['sources'] or a['config']!=b['config']:raise ValueError('Same source/config continuation required')
    A=a['runtime']['payload']['state'];B=b['runtime']['payload']['state'];checks={}
    for field in ('q','v','circuit'):checks[field]=difference(A['drive'][field],B['drive'][field],1e-8)
    checks['clock']=difference(A['drive']['time'],B['drive']['time'],1e-10)
    checks['topology']=dict(passed=A['modes']==B['modes'] and all(A['drive'][k]==B['drive'][k] for k in ('mode','isolated','bms_open')) and a['memory']==b['memory'])
    return dict(passed=all(v['passed'] for v in checks.values()),checks=checks)


def run(campaign,resumes,output):
    if output.exists():raise ValueError('Fresh output required')
    report=read(campaign/'summary.json');ref=refinement(campaign/'hit',campaign/'refined')
    cont={str(path):continuation(campaign/'hit',path) for path in resumes}
    checks=dict(campaign=report['passed'],refinement=ref['passed'],continuation=len(cont)>=2 and all(x['passed'] for x in cont.values()))
    result=dict(passed=all(checks.values()),checks=checks,refinement=ref,continuation=cont,tests=report['tests'],
        scope='Reduced same-store launch/payout/receiver numerical checkpoint; not selected launcher, resolved slack or hardware acceptance')
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,required=True);p.add_argument('--resume',type=Path,action='append',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.campaign,args.resume,args.output)['passed'] else 1)
