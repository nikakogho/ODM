"""One 10 ms stalled-interval trial with per-stage Radau Newton fallback.

Question: does updating the Jacobian at each collocation stage cross the
unilateral short-cell transitions that defeat simplified Newton? Same physical
state, 1e-6 tolerance, physical-unit allocation and independent heat gate.
120 s interval review; success must then pass a temporal comparison.
"""
from pathlib import Path
from contextlib import nullcontext
from dataclasses import asdict,replace
import argparse,hashlib,time
import numpy as np
from scripts import n09_full_newton_radau as method,n09_brake_only_tangent as tangent,n05_stiff_interval as stiff,artifact_json
from work import n09_branch_matrix_probe as loader,n09_direct_probe as probe


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--tolerance',type=float,default=1e-6);p.add_argument('--held-response',action='store_true');args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh method probe required')
    old,m,e,s,fixed=loader.load(args.input);start=s;args.output.mkdir();began=time.perf_counter();before=probe.sources()
    if any(old['sources'].get(k)!=v for k,v in loader.cp.a.source_manifest().items()):raise ValueError('Unchanged physical equations required')
    if artifact_json.normalize(asdict(m))!=old['model']:raise ValueError('Exact model required')
    from scripts import n09_held_response as held
    protocol=dict(scope=__doc__,sources=before,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),tolerance=args.tolerance,duration_s=.01,held_response=args.held_response,
        held_response_sha256=hashlib.sha256(Path(held.__file__).read_bytes()).hexdigest(),
        numerical_method='Radau with per-stage Newton fallback',helper_sha256=hashlib.sha256(Path(method.__file__).read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    y,rhs,_=loader.cp.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    prepared=tangent.Prepared(m,e,s.drive,fixed);prepared.evaluate(m,e,s.drive,fixed,False)
    if args.held_response:
        system=loader.cp.a.d.ports.Sticking(m.mechanical,np.asarray(s.drive.q),np.asarray(s.drive.v),brake=True,clutch=False,fixed=fixed)
        held.Prepared(system).response(system.q,system.v,e(s.drive.q,s.drive.v)[0])
    warm=time.perf_counter()-began;base=loader.cp.a.energy(m,e,s)
    original=stiff.solve_ivp;instances=[]
    class Observed(method.FullNewtonRadau):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);instances.append(self)
    def solve(*a,**kw):return original(*a,**{**kw,'method':Observed})
    failure=None;row=None;stiff.solve_ivp=solve
    try:
        with held.installed() if args.held_response else nullcontext():
            s,row=stiff.advance(m,e,s,.01,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=args.tolerance,maximum_step=.001,
                mechanical_jacobian='brake-only-local',error_scale='brake-guide-v1',diagnostics=lambda d:dict(energy_error_J=abs(loader.cp.a.energy(m,e,replace(start,drive=d))-base)))
    except Exception as error:failure=repr(error)
    finally:stiff.solve_ivp=original
    result=dict(protocol=protocol,input=old['input'],model=old['model'],environment=old['environment'],sources=before,initial_state=asdict(start),final_state=asdict(s),
        completed=failure is None,failure=failure,interval=row,fallback=[dict(calls=x.fallback_calls,successes=x.fallback_successes,domain_rejections=x.domain_rejections,fallback_iterations=x.fallback_iterations,nfev=x.nfev,njev=x.njev,nlu=x.nlu,last_internal_time_s=x.t) for x in instances],
        wall_s=time.perf_counter()-began,warmup_s=warm,sources_unchanged=before==probe.sources() and protocol['helper_sha256']==hashlib.sha256(Path(method.__file__).read_bytes()).hexdigest() and protocol['held_response_sha256']==hashlib.sha256(Path(held.__file__).read_bytes()).hexdigest())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:result[k] for k in ('completed','failure','fallback','wall_s','warmup_s')},flush=True)


if __name__=='__main__':main()
