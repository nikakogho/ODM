"""Bounded physical held wait for the unchanged re-engagement guard."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from scripts import continue_n10_service_cycle as cycle,verify_n10_sink_restart as held


def run(checkpoint,output,*,tolerance=1e-7,maximum_wait_s=2.):
    if output.exists():raise ValueError('Fresh waiting probe required')
    if maximum_wait_s!=2. or tolerance not in (1e-7,1e-8):raise ValueError('Declared two-second wait and tolerance required')
    output.mkdir(parents=True);began=time.perf_counter()
    before={**cycle.sources(),**{str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,held.__file__)}}
    m,e,state,cp,digest=cycle.load(checkpoint);initial=state;checks=[];failure=None;ready=False
    rows=[]
    try:
        while True:
            guard=None
            try:_,guard=cycle.reengage(m,e,state,tuple(cp['fixed']));ready=True
            except ValueError as error:guard={'passed':False,'reason':str(error)}
            checks.append(dict(time_s=state.drive.time,guard=guard))
            if ready or state.drive.time>=initial.drive.time+maximum_wait_s-1e-12:break
            if time.perf_counter()-began>600:raise RuntimeError('Re-engagement wait review budget')
            state,row=held.tail(m,e,state,end_s=min(initial.drive.time+maximum_wait_s,state.drive.time+.01),fixed=tuple(cp['fixed']),tolerance=tolerance)
            rows.append(dict(**row,state=asdict(state)))
            error=cycle.core.h.accounted(m,state)+e.potential(state.drive.q)+cp['initial_thermal_offset_J']-cp['physical_energy_reference_J']
            if abs(error)>1e-5:raise RuntimeError('Unbroken physical energy gate')
    except Exception as error:failure=repr(error)
    current={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in before}
    result=dict(passed=ready and failure is None and before==current,ready=ready,failure=failure,initial=asdict(initial),final=asdict(state),
        checks=checks,rows=rows,tolerance=tolerance,wait_s=state.drive.time-initial.drive.time,elapsed_s=time.perf_counter()-began,
        source_manifest=before,sources_unchanged=before==current,parent_sha256=digest,hardware_safe=False,
        scope='Physical isolated hold until unchanged re-engagement guard passes; no next movement, speed reset or real clutch qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('initial','final','checks','rows','source_manifest')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);a=p.parse_args()
    raise SystemExit(0 if run(a.checkpoint,a.output,tolerance=a.tolerance)['passed'] else 1)
