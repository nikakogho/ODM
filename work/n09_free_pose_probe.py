"""Guarded cable-branch derivative: independent Jacobian and interval checks.

Retained states are diagnostic origins, not migrated qualification receipts.
The actual physical equations are source-identical to the retained release.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,json,time,hashlib
import numpy as np
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,n09_free_pose_cable_tangent as tangent,physical_increment_jacobian as numerical,n09_state_comparison as compare,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--derivative',choices=['held-pose-cable','held-pose-structured'],default='held-pose-cable');p.add_argument('--method',choices=['Radau','BDF'],default='Radau');args=p.parse_args()
    if args.derivative=='held-pose-structured':
        from scripts import n09_free_pose_structured as tangent
    else:
        from scripts import n09_free_pose_cable_tangent as tangent
    if args.output.exists():raise ValueError('Fresh evidence required')
    args.output.mkdir();raw_path=Path('work/n09-direct-support-release-v2/raw.json');raw=json.loads(raw_path.read_text());initial=json.loads(Path('work/n09-direct-initial16-v4/summary.json').read_text());before=cp.sources()
    if not raw['sources_unchanged'] or any(raw['sources'].get(k)!=v for k,v in cp.a.source_manifest().items()):raise ValueError('Exact unchanged physical sources required')
    m,e,template,_=cp.a.build(raw['input'])
    if artifact_json.normalize(asdict(m))!=raw['model']:raise ValueError('Same physical model required')
    receiver=cp.a.e.Spring(cp.a.e.Point('world',(0.,0.,0.)),cp.a.e.Point('hook'),0.,100000.,100.)
    e=cp.a.restart.restore(cp.legacy.native_template(replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))),initial['environment'])
    def state(time):
        r=next(x for x in raw['frames'] if abs(x['time_s']-time)<1e-10)
        return cp.a.restart.restore(cp.legacy.native_template(replace(template,modes=(0,0))),r['state'])
    start=cp.a.restart.restore(cp.legacy.native_template(replace(template,modes=(0,0))),initial['state']);base=cp.a.energy(m,e,start)
    protocol=dict(sources=before,raw_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),jacobian_origin_s=.08,jacobian_step=1e-7,
        jacobian_entry_atol=1.,jacobian_entry_rtol=2e-4,jacobian_relative_norm_gate=1e-5,interval_origin_s=.09,duration_s=.01,
        tolerances=[1e-6,1e-7],maximum_step_s=.001,per_interval_budget_s=120.,full_state_agreement_gate=1e-5,derivative=args.derivative,method=args.method,scope=__doc__)
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    began=time.perf_counter();s=state(.08);y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=(),isolated=True,clutch_capacity=120.,brake_capacity=145.,_event_probe=True);rhs(y)
    derivative=tangent.Derivative(m,e,s.drive,(),(120.,145.));z=np.zeros_like(y)
    analytic=derivative.evaluate(0.,z,y,1e-7);finite=numerical.evaluate(lambda t,z:rhs(y+z),0.,z,y,1e-7)
    relative=float(np.linalg.norm(analytic-finite)/np.linalg.norm(finite));maximum=float(np.max(abs(analytic-finite)))
    checked=dict(passed=relative<=1e-5 and np.allclose(analytic,finite,atol=1.,rtol=2e-4),relative_norm=relative,maximum_entry_error=maximum,wall_s=time.perf_counter()-began)
    (args.output/'jacobian.json').write_text(artifact_json.dumps(checked),encoding='utf-8');print(checked,flush=True)
    rows={};s=state(.09)
    if checked['passed']:
        for name,tol in [('base',1e-6),('fine',1e-7)]:
            began=time.perf_counter()
            try:
                end,row=stiff.advance(m,e,s,.01,fixed=(),clutch_capacity=120.,brake_capacity=145.,isolated=True,tolerance=tol,maximum_step=.001,
                    method=args.method,jacobian_step=1e-7,mechanical_jacobian=args.derivative,diagnostics=lambda d:dict(energy_error_J=abs(cp.a.energy(m,e,replace(s,drive=d))-base)))
                error=abs(cp.a.energy(m,e,end)-base)
                result=dict(completed=row['event'] is None and abs(end.drive.time-.1)<1e-10,interval=row,final_state=asdict(end),energy_error_J=error,energy_passed=error<=raw['energy_gate_J'])
            except Exception as error:result=dict(completed=False,failure=repr(error))
            result.update(wall_s=time.perf_counter()-began,sources_unchanged=before==cp.sources());rows[name]=result
            (args.output/(name+'.json')).write_text(artifact_json.dumps(result),encoding='utf-8');print(name,{k:v for k,v in result.items() if k not in ('interval','final_state')},flush=True)
    agreement=compare.compare(rows['base']['final_state'],rows['fine']['final_state'],gate=1e-5) if len(rows)==2 and all(r.get('completed') and r.get('energy_passed') for r in rows.values()) else None
    summary=dict(jacobian=checked,cases={k:{a:b for a,b in v.items() if a not in ('interval','final_state')} for k,v in rows.items()},comparison=agreement,
        sources=before,sources_unchanged=before==cp.sources(),scope=__doc__,instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8')


if __name__=='__main__':main()
