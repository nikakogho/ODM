"""Free suspension equilibrium/disturbance tests in the unchanged N04 runtime.

Starts at a newly designed preloaded equilibrium, NOT the earlier launch or
load-transfer checkpoint. World anchor fixed, actual ideal brake port holds
the spool; no body or carrier guides, cradle or invented contact reaction.
"""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import n04_model as a,n05_stiff_interval as stiff,artifact_json
from work import n10_mission_body_review as review


def run(source,output,duration=1.):
    if output.exists():raise ValueError('Fresh suspension run required')
    if not .2<=duration<=2.:raise ValueError('Bounded local-disturbance horizon')
    c=json.loads((source/'input.json').read_bytes());check=json.loads((source/'summary.json').read_bytes())
    if not check['passed']:raise ValueError('Passing current candidate screen required')
    paths=[source/'input.json',source/'summary.json',Path(__file__),Path(review.__file__)]
    before={**a.source_manifest(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    output.mkdir(parents=True);m,env,initial,info=a.build(c);n=m.mechanical.size;fixed=(7,8,9);prepared=review.geometry(c)
    (output/'execution.json').write_text(artifact_json.dumps(dict(status='started',source_manifest=before)),encoding='utf-8')
    original=a.restart.canonical(asdict(initial));start=time.perf_counter();packing_dt=m.electrical.transfer.dt
    print(dict(phase='compile_without_state_advance'),flush=True)
    a.h.system(m,initial.drive,env,fixed)
    y,rhs,_=a.d.interval(m,replace(initial.drive,mode='free',isolated=True),fixed=fixed,environment=env,
                        request=0.,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
    if not np.isfinite(rhs(y)).all() or original!=a.restart.canonical(asdict(initial)):raise ValueError('Pure finite warmup required')
    warm=time.perf_counter()-start;print(dict(phase='warm',elapsed_s=warm),flush=True)
    (output/'warmup.json').write_text(artifact_json.dumps(dict(warmup_s=warm,state_unchanged=True)),encoding='utf-8')
    schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=145.,isolated=True)]
    def observe(s):
        q=np.array(s.drive.q);v=np.array(s.drive.v);straps=[]
        for spring in env.springs:
            p,J=a.e.point(m.mechanical,q,spring.a);b,K=a.e.point(m.mechanical,q,spring.b)
            dist=np.linalg.norm(b-p);speed=float((b-p)@((K-J)@v)/dist)
            tension=max(0.,spring.stiffness*(dist-spring.rest)+spring.damping*speed) if dist>spring.rest else 0.
            straps.append(dict(tension_N=tension,end_a_m=p,end_b_m=b))
        row=dict(time=s.drive.time,q=q,v=v,phase='free-braked-suspension',straps=straps,
                 person_travel_m=q[n-7]-initial.drive.q[n-7],support_N={},fixed_coordinates=list(fixed))
        body=review.frame(c,prepared,row)
        M,_,G,free,target=a.h.system(m,s.drive,env,fixed)
        C=np.column_stack((G[:,1],np.eye(n)[:,fixed]));R=np.linalg.solve(M,C)
        loads=np.linalg.solve(C.T@R,np.r_[target[1],np.zeros(3)]-C.T@free)
        row.update(body=body,required_brake_Nm=float(loads[0]),energy_J=a.energy(m,env,s))
        return row
    def advance(s,tol,step):
        end,detail=stiff.advance(m,env,s,.02,fixed=fixed,request=0.,clutch_capacity=0.,brake_capacity=145.,
            isolated=True,tolerance=tol,maximum_step=step)
        if not detail['completed_interval'] or detail['event'] is not None:raise RuntimeError('Release diagnostic reached a port event or incomplete interval')
        return end,detail
    results={}
    for name,axis in [('equilibrium',None),('pitch_rate',0),('roll_rate',2),('sideways_speed',3)]:
        v=np.zeros(n)
        if axis is not None:
            if axis==3:v[0]=.05
            else:
                omega=np.zeros(3);omega[axis]=.1
                v[3:6]=np.linalg.solve(a.w.rotation(np.array(initial.drive.q[3:6]))[1],omega)
        seed=replace(initial,drive=replace(initial.drive,v=tuple(v),isolated=True))
        length=.2 if axis is None else duration;count=round(length/.02)
        if abs(count*.02-length)>1e-10:raise ValueError('Horizon on fixed observation grid')
        pair=[]
        for label,tol,step in [('normal',1e-7,.002),('tight',1e-8,.001)]:
            dest=output/(name+'-'+label);dest.mkdir();s=seed;rows=[observe(s)];intervals=[];error=None;replay=None
            E0=a.energy(m,env,s);began=time.perf_counter()
            (dest/'initial.json').write_text(artifact_json.dumps(a.pack(c,m,env,s,schedule,packing_dt,E0)),encoding='utf-8')
            try:
                for j in range(count):
                    if j==count-5:
                        replay=a.pack(c,m,env,s,schedule,packing_dt,E0)
                        (dest/'replay-start.json').write_text(artifact_json.dumps(replay),encoding='utf-8')
                    s,detail=advance(s,tol,step);intervals.append(detail);rows.append(observe(s))
                    if rows[-1]['body']['overlaps']:raise RuntimeError('Body/equipment overlap: physical continuation not credited')
                    if abs(rows[-1]['required_brake_Nm'])>145.:raise RuntimeError('Assumed brake capacity exhausted')
                    if j%10==9:print(dict(case=name,pair=label,time=s.drive.time,rotation=rows[-1]['body']['carrier_rotation_change_deg']),flush=True)
                    if time.perf_counter()-began>600.:raise RuntimeError('Local disturbance run budget exceeded')
            except Exception as e:error=repr(e)
            replay_exact=False
            if error is None and replay is not None:
                _,mm,ee,rs,*_=a.unpack(artifact_json.dumps(replay))
                if mm!=m or ee!=env:raise ValueError('Restart model/environment changed')
                for _ in range(5):rs,_=advance(rs,tol,step)
                replay_exact=rs==s
            energy=max(abs(r['energy_J']-E0) for r in rows)
            summary=dict(completed=error is None and len(rows)==count+1,error=error,replay_exact=replay_exact,
                maximum_energy_error_J=energy,maximum_brake_Nm=max(abs(r['required_brake_Nm']) for r in rows),
                maximum_carrier_rotation_deg=max(r['body']['carrier_rotation_change_deg'] for r in rows),
                maximum_person_rotation_deg=max(r['body']['person_rotation_change_deg'] for r in rows),
                maximum_strap_N=max(b['tension_N'] for r in rows for b in r['straps']),
                no_body_overlap=not any(r['body']['overlaps'] for r in rows),tolerance=tol,maximum_step_s=step,
                duration_s=s.drive.time,elapsed_s=time.perf_counter()-began)
            summary['passed']=summary['completed'] and replay_exact and energy<1e-4 and summary['no_body_overlap']
            for filename,value in [('summary',summary),('frames',rows),('intervals',intervals),('final',a.pack(c,m,env,s,schedule,packing_dt,E0))]:
                (dest/(filename+'.json')).write_text(artifact_json.dumps(value),encoding='utf-8')
            pair.append((summary,rows));print(dict(case=name,pair=label,**summary),flush=True)
        same=len(pair[0][1])==len(pair[1][1]);delta_q=delta_v=None
        if same:
            delta_q=float(np.max(abs(np.array([r['q'] for r in pair[0][1]])-np.array([r['q'] for r in pair[1][1]]))))
            delta_v=float(np.max(abs(np.array([r['v'] for r in pair[0][1]])-np.array([r['v'] for r in pair[1][1]]))))
        results[name]=dict(normal=pair[0][0],tight=pair[1][0],max_coordinate_difference=delta_q,max_coordinate_rate_difference=delta_v,
            passed=all(p[0]['passed'] for p in pair) and same and delta_q<1e-5 and delta_v<1e-4)
    unchanged=all(hashlib.sha256((Path(k) if Path(k).is_absolute() else a.restart.ROOT/k).read_bytes()).hexdigest()==v for k,v in before.items())
    result=dict(scope=__doc__,cases=results,passed=unchanged and all(r['passed'] for r in results.values()),
        source_manifest=before,sources_unchanged=unchanged,warmup_s=warm,fixed_coordinates=list(fixed),
        full_mission_qualified=False,hardware_qualified=False,limits='Prescribed world anchor; ideal 145 Nm brake; rigid frame; equivalent one-cell route; sealed carried gas; synthetic preloaded initial equilibrium, not launch or load-transfer continuation.')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(dict(passed=result['passed'],sources_unchanged=unchanged),flush=True)
    (output/'execution.json').write_text(artifact_json.dumps(dict(status='finished',passed=result['passed'],source_manifest=before)),encoding='utf-8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=1.);x=p.parse_args()
    raise SystemExit(0 if run(x.source,x.output,x.duration)['passed'] else 1)
