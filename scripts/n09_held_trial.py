"""Bounded diagnostic of an analytic mechanical Jacobian, not a release path.

The process-local derivative override is explicit in the artifact. It changes
no physical RHS or on-disk runtime source. Qualify/integrate before promotion.
"""
import argparse,hashlib,json
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scripts import n09_supported_stress as stress,n09_held_tangent as tangent,physical_increment_jacobian as jac,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cells',type=int,default=8);p.add_argument('--duration',type=float,default=.2);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--kind',choices=('stop','sway'),default='stop');p.add_argument('--tolerance',type=float,default=1e-9);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    _,m,e,s,fixed,_,_=stress.fixture(args.kind,args.cells);mm=m.mechanical
    prepared=tangent.Prepared(m,e,s.drive,fixed);system=prepared.system
    _,cheap,_=stress.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,_event_probe=True)
    original=jac.evaluate;counts={'used':0,'fallback':0,'cheap_derivative_rhs_calls':0};n=system.size
    def derivative(rhs,time,z,origin,relative_step=1e-6):
        if len(z)!=2*n+13:counts['fallback']+=1;return original(rhs,time,z,origin,relative_step)
        def rates(t,delta):
            counts['cheap_derivative_rhs_calls']+=1
            return cheap(origin+delta,_rates_only=True)
        result=original(rates,time,z,origin,relative_step)
        y=origin+z;q=system.expand(y[:n]);v=system.mapping(y[:n])@y[n:2*n]
        drive=replace(s.drive,q=tuple(q),v=tuple(v));_,K,C=tangent.mechanical_blocks(m,e,drive,fixed,prepared)
        result[n:2*n,:n]=K;result[n:2*n,n:2*n]=C;result[n:2*n,2*n]=prepared.current_column;counts['used']+=1
        return result
    with patch.object(jac,'evaluate',derivative):
        r=stress.run(args.kind,args.cells,duration=args.duration,tolerance=args.tolerance,maximum_step=.0005,method='BDF',interval=.05)
    r['numerical_override']=dict(kind='diagnostic analytic held mechanical q/v tangent',counts=counts,
        source_sha256={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in (Path(__file__),Path(tangent.__file__))})
    r['scope']='Diagnostic Jacobian trial only; not release or full-N09 qualification'
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(artifact_json.normalize(r),separators=(',',':'),allow_nan=False))
    print({k:v for k,v in r.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources')},flush=True)
