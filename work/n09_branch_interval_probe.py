"""Bounded exact-physical-state trial of the contact-branch Newton derivative.

Same RHS/model/environment and error/heat gates; numerical derivative changes
explicitly. This diagnostic is not a source-identical trajectory continuation.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,time,hashlib
from scripts import artifact_json,n05_stiff_interval as stiff,n09_brake_branch_tangent as tangent
from work import n09_branch_matrix_probe as loader,n09_direct_probe as probe


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=.01)
    p.add_argument('--jacobian',choices=['brake-only-local','brake-only-branch'],default='brake-only-branch');args=p.parse_args()
    if args.output.exists() or not 0<args.duration<=.01:raise ValueError('Fresh branch interval diagnostic required')
    args.output.mkdir();before=probe.sources();old,m,e,s,fixed=loader.load(args.input);start=s
    if any(old['sources'].get(k)!=v for k,v in loader.cp.a.source_manifest().items()):raise ValueError('Unchanged physical equations required')
    if artifact_json.normalize(asdict(m))!=old['model']:raise ValueError('Exact physical model required')
    protocol=dict(scope=__doc__,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),sources=before,duration_s=args.duration,interval_budget_s=120.,mechanical_jacobian=args.jacobian,
        tolerance=old['protocol']['tolerance'],error_scale=old['protocol']['error_scale'],script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');began=time.perf_counter()
    y,rhs,_=loader.cp.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True);rhs(y)
    tangent.Prepared(m,e,s.drive,fixed).evaluate(m,e,s.drive,fixed,False)
    warm=time.perf_counter()-began;failure=None;row=None;base=loader.cp.a.energy(m,e,s)
    try:
        s,row=stiff.advance(m,e,s,args.duration,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=protocol['tolerance'],maximum_step=.001,
            mechanical_jacobian=args.jacobian,error_scale=protocol['error_scale'],diagnostics=lambda d:dict(energy_error_J=abs(loader.cp.a.energy(m,e,replace(start,drive=d))-base)))
    except Exception as error:failure=repr(error)
    result=dict(protocol=protocol,input=old['input'],model=old['model'],environment=old['environment'],sources=before,initial_state=asdict(start),final_state=asdict(s),interval=row,completed=failure is None,failure=failure,
                sources_unchanged=before==probe.sources(),warmup_s=warm,wall_s=time.perf_counter()-began)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:result[k] for k in ('completed','failure','wall_s','warmup_s')},flush=True)


if __name__=='__main__':main()
