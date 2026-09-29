"""Retain rejected/trial states to diagnose the free-release runtime stall.

Trial samples are solver diagnostics, not accepted physical trajectory data.
The RHS, tolerances, event handling and budgets are unchanged.
"""
from pathlib import Path
from dataclasses import replace,asdict
from collections import deque
import argparse,json,time,hashlib
import numpy as np
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,n09_rolling_guide as rolling,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh diagnostic required')
    args.output.mkdir();raw=json.loads(Path('work/n09-direct-support-release-v2/raw.json').read_text());initial=json.loads(Path('work/n09-direct-initial16-v4/summary.json').read_text());before=cp.sources()
    if not raw['sources_unchanged'] or any(raw['sources'].get(k)!=v for k,v in cp.a.source_manifest().items()):raise ValueError('Unchanged physical equations required')
    m,e,s,_=cp.a.build(raw['input'])
    if artifact_json.normalize(asdict(m))!=raw['model']:raise ValueError('Same physical model required')
    receiver=cp.a.e.Spring(cp.a.e.Point('world',(0.,0.,0.)),cp.a.e.Point('hook'),0.,100000.,100.)
    e=cp.a.restart.restore(cp.legacy.native_template(replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))),initial['environment'])
    s=cp.a.restart.restore(cp.legacy.native_template(replace(s,modes=(0,0))),raw['frames'][-1]['state'])
    y,rhs,finish=cp.a.d.interval(m,s.drive,environment=e,fixed=(),isolated=True,clutch_capacity=120.,brake_capacity=145.);rhs(y)
    n=rhs.coordinate_count;calls=0;last=deque(maxlen=24);samples={};solve=stiff.solve_ivp
    def observed(fun,span,start,**kw):
        def wrapped(t,z):
            nonlocal calls
            calls+=1;last.append((float(t),z.copy()))
            bucket=int(t/.0005)
            if bucket not in samples:samples[bucket]=(float(t),z.copy())
            return fun(t,z)
        return solve(wrapped,span,start,**kw)
    protocol=dict(start_s=.09,duration_s=.01,tolerance=1e-6,method='Radau',jacobian_step=1e-7,error_scale='uniform',budget_s=120.,sources=before,scope=__doc__)
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');stiff.solve_ivp=observed;began=time.perf_counter()
    try:
        end,row=stiff.advance(m,e,s,.01,fixed=(),clutch_capacity=120.,brake_capacity=145.,isolated=True,tolerance=1e-6,maximum_step=.001,method='Radau',jacobian_step=1e-7)
        result=dict(completed=True,interval=row,final_state=asdict(end))
    except Exception as error:result=dict(completed=False,failure=repr(error))
    finally:stiff.solve_ivp=solve
    def inspect(record):
        t,z=record;d=finish(y+z,t,check=False);mm=m.mechanical;q=np.asarray(d.q);v=np.asarray(d.v);points=cp.a.w.kinematics(mm,q)[3]
        R=cp.a.w.rotation(q[3:6])[0];axis=R@np.asarray(mm.guide_axis);center=q[:3]+R@(np.asarray(e.guide.center)+np.asarray(mm.carriage_slope)*(q[6]-mm.carriage_reference_length))
        shape=[]
        for i in range(mm.cells):
            edge=points[i+1]-points[i];h=cp.a.w.reference_element(mm,q[6],i)[0]
            shape.append(dict(cell=i,length=float(np.linalg.norm(edge)),reference_length=h,strain=float(np.linalg.norm(edge)/h-1)))
        f,H,U,g=rolling.evaluate(mm,q,v,e.guide,e.order);acc=rhs(y+z)[n:2*n]
        return dict(time_s=d.time,trial_not_accepted=True,state=asdict(d),maximum_acceleration=float(max(abs(acc))),maximum_coordinate_speed=float(max(abs(v))),
            guide=g,guide_heat_W=H,guide_energy_J=U,guide_axis=axis,guide_center=center,cable_shape=shape)
    result.update(samples=[inspect(samples[k]) for k in sorted(samples)],last_trials=[inspect(r) for r in last],rhs_calls=calls,wall_s=time.perf_counter()-began,
        sources_unchanged=before==cp.sources(),scope=__doc__,instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('samples','last_trials','final_state','interval')},flush=True)


if __name__=='__main__':main()
