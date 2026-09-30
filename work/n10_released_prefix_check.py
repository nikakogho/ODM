"""Validate the first 0.1 s of actual guide release; stop before studying invalid post-overlap motion."""
import argparse,copy,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import n07_mission as mission,artifact_json
from work import n10_mission_body_review as body


def run(parent,output):
    if output.exists():raise ValueError('Fresh release check required')
    before=mission.sources();original=parent.read_bytes();p=json.loads(original)
    c,m,base,s,memory,mc,control,env,fixed,energy,numerics=mission.unpack(parent)
    if control['phase']!='lift' or fixed:raise ValueError('Actual free-release checkpoint required')
    t0=s.drive.time;end=t0+.1;digest=mission.a.restart.digest(asdict(s));output.mkdir(parents=True)
    sources={str(x.resolve()):hashlib.sha256(x.read_bytes()).hexdigest() for x in (parent,Path(__file__),Path(body.__file__),Path('work/n11_body_package_screen.py'))}
    protocol=dict(scope=__doc__,parent_sha256=hashlib.sha256(original).hexdigest(),physical_start_digest=digest,
        start_s=t0,end_s=end,tolerances=[1e-7,1e-8],maximum_steps_s=[.002,.001],
        expected_terminal='Full mission horizon exhausted before completed hold',
        comparison_limits=dict(position_m=.002,velocity_m_s=.005,angle_rad=.005,angular_coordinate_rate_rad_s=.005,current_A=.2),
        sources=sources,full_mission_qualification=False)
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    start=time.perf_counter();a=mission.a
    a.h.system(m,s.drive,env,fixed)
    y,rhs,_=a.d.interval(m,replace(s.drive,mode='free',isolated=False),fixed=fixed,
        environment=env,request=0.,clutch_capacity=0.,brake_capacity=0.,_event_probe=True)
    if not np.all(np.isfinite(rhs(y))) or digest!=a.restart.digest(asdict(s)):raise ValueError('Warmup changed physical state')
    setup=time.perf_counter()-start
    if setup>240:raise RuntimeError('Cold setup budget exceeded')
    rows=[]
    for name,tol,step in zip(('normal','tight'),protocol['tolerances'],protocol['maximum_steps_s']):
        seed=copy.deepcopy(p);seed['payload']['launch_state']['payload']['numerics'].update(tolerance=tol,maximum_step=step)
        inner=seed['payload']['launch_state'];inner['sha256']=a.restart.digest(inner['payload']);seed['sha256']=a.restart.digest(seed['payload'])
        path=output/(name+'-seed.json');path.write_text(a.restart.canonical(seed),encoding='utf-8')
        loaded=mission.unpack(path)
        if a.restart.digest(asdict(loaded[3]))!=digest:raise ValueError('Numerical branch changed physical starting state')
        r=mission.run(output/name,resume=path,duration=end,budget=300.)
        frames=json.loads((output/name/'frames.json').read_bytes());prepared=body.geometry(c['input'])
        metrics=[body.frame(c['input'],prepared,row) for row in frames]
        first=next((row for row in metrics if row['overlaps']),None)
        row=dict(name=name,summary=r,frames=frames,body=metrics,first_overlap=first,
            numerical_prefix_completed=abs(r['final_time_s']-end)<1e-10 and r['error']=="RuntimeError('"+protocol['expected_terminal']+"')" and r['checks']['energy'] and r['checks']['sources_unchanged'])
        rows.append(row);print(dict(case=name,prefix_completed=row['numerical_prefix_completed'],first_overlap=first),flush=True)
    A,B=rows;n=len(s.drive.q);positions=[0,1,2,6,*range(7,n-8),*range(n-8,n-5)];angles=[3,4,5,*range(n-5,n-2)]
    checks=dict(prefixes_completed=all(r['numerical_prefix_completed'] for r in rows),
        clocks=[r['time'] for r in A['frames']]==[r['time'] for r in B['frames']])
    errors={}
    if checks['clocks']:
        for name,key,indices,limit in (('position_m','q',positions,.002),('velocity_m_s','v',positions,.005),('angle_rad','q',angles,.005),('angular_coordinate_rate_rad_s','v',angles,.005),('current_A','circuit',[0],.2)):
            x,y=[np.array([f[key] for f in r['frames']])[:,indices] for r in rows]
            errors[name]=float(np.max(abs(x-y)));checks[name]=errors[name]<=limit
    checks['sources_unchanged']=before==mission.sources() and all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==v for k,v in sources.items())
    result=dict(protocol=protocol,checks=checks,errors=errors,numerical_comparison_passed=all(checks.values()),
        body_geometry_passed=all(r['first_overlap'] is None for r in rows),first_overlaps=[r['first_overlap'] for r in rows],
        maximum_person_rotation_deg=[max(x['person_rotation_change_deg'] for x in r['body']) for r in rows],
        maximum_carrier_rotation_deg=[max(x['carrier_rotation_change_deg'] for x in r['body']) for r in rows],
        setup_s=setup,whole_mission_passed=False,hardware_qualified=False)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.parent,a.output);raise SystemExit(0 if r['numerical_comparison_passed'] else 1)
