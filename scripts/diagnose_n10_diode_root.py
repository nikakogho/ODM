"""Read-only RHS wrapper records exactly which endpoint validation fails."""
import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import time
import traceback
from scripts import n10_power_loss_probe as probe,run_n10_service as service


def run(source,checkpoint,output):
    if output.exists():raise ValueError('Fresh diagnostic output required')
    raw=source.read_bytes();report=json.loads(raw)
    m,env,template,saved,_=probe.load(checkpoint)
    state=service.restart.restore(template,report['final'])
    # Avoid cold compilation for a single local interval; same physical RHS.
    m=replace(m,numerical_backend='reference')
    if not report['injected'] or state.drive.inverter_state.powered:raise ValueError('Actual failed unpowered state required')
    original=service.d.interval;violations=[];failure=None;result=None;began=time.perf_counter()
    def interval(*args,**kwargs):
        origin,rhs,finish=original(*args,**kwargs)
        def observed(final,elapsed,check=True):
            try:return finish(final,elapsed,check=check)
            except ValueError:
                s=finish(final,elapsed,check=False)
                violations.append(dict(elapsed=elapsed,check=check,current_A=s.circuit[0],bus_V=s.circuit[1],inverter=vars(s.inverter_state)))
                raise
        return origin,rhs,observed
    def command(s):return service.policy.force(s,length=saved['length'],travel=saved['travel'],mass=m.mechanical.hook_mass+m.mechanical.density/2,motion_authorized=True,unload_authorized=False)
    service.d.interval=interval
    try:
        _,result=service.stiff.advance(m,env,state,.01,fixed=tuple(saved['fixed']),command=command,clutch_capacity=120.,brake_capacity=None,isolated=False,tolerance=1e-7,maximum_step=.001)
    except Exception:failure=traceback.format_exc()
    finally:service.d.interval=original
    output.mkdir(parents=True)
    out=dict(source_sha256=hashlib.sha256(raw).hexdigest(),violations=violations,traceback=failure,result=result,elapsed_s=time.perf_counter()-began,
             scope='Same retained failure state, reference mechanics backend, endpoint validation instrumentation only')
    (output/'summary.json').write_text(json.dumps(out,indent=2,allow_nan=False),encoding='utf-8')
    print(out,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.checkpoint,a.output)
