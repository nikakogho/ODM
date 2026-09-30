"""Bounded SAME-model reference/compiled mechanics comparison, no new solver."""
import argparse,json,time,hashlib
from dataclasses import replace
from pathlib import Path
import numpy as np
from scripts import run_n10_service as service


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);manifest={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};rows=[]
    m,env,state,fixed,_=service.fixture()
    for backend in ('reference','compiled'):
        model=replace(m,numerical_backend=backend);start=time.perf_counter()
        y,rhs,finish=service.d.interval(model,state.drive,request=-1000.,clutch_capacity=120.,brake_capacity=None,fixed=fixed,environment=env)
        first=rhs(y);initialization=time.perf_counter()-start
        start=time.perf_counter()
        for _ in range(30):result=rhs(y)
        rows.append(dict(backend=backend,first_call_s=initialization,repeated_call_s=(time.perf_counter()-start)/30,rhs=result.tolist(),energy=service.d.accounted(model,state.drive)))
        print({k:v for k,v in rows[-1].items() if k!='rhs'},flush=True)
    error=float(np.max(np.abs(np.asarray(rows[0]['rhs'])-rows[1]['rhs'])))
    energy=abs(rows[0]['energy']-rows[1]['energy'])
    passed=error<1e-8 and energy<1e-8 and manifest=={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report=dict(passed=passed,rhs_absolute_error=error,energy_error_J=energy,rows=rows,source_manifest=manifest,
        scope='Initial held supported RHS and energy only. Same physics backend performance probe; not a motion qualification or a new solver.')
    (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.output)['passed'] else 1)
