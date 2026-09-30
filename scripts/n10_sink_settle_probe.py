"""Continue the retained failed stop under powered position hold, never reset.

Determines a settling allowance before another full sink-service experiment.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np
from scripts import run_n10_sink_service as service


def ready(rows,target,window_s=.2):
    if not rows or not math.isfinite(target) or not math.isfinite(window_s) or window_s<=0:raise ValueError('Finite nonempty settling window required')
    latest=rows[-1]['time_s'];selected=[r for r in rows if r['time_s']>=latest-window_s-1e-12]
    if len(selected)<2 or latest-selected[0]['time_s']<window_s-1e-10:return False
    times=np.array([r['time_s'] for r in selected])
    if not np.all(np.isfinite(times)) or np.any(np.diff(times)<=0) or np.max(np.diff(times))>.01000000001:return False
    return all(math.isfinite(r[k]) and abs(r[k]-offset)<limit for r in selected
               for k,offset,limit in (('paid_length_m',target,.005),('paid_speed_m_s',0.,.01),('payload_speed_m_s',0.,.01)))


def run(checkpoint,output):
    if output.exists():raise ValueError('Fresh output required')
    saved=json.loads(checkpoint.read_bytes());root=service.core.restart.ROOT
    for name,digest in saved['source_manifest'].items():
        p=Path(name);p=p if p.is_absolute() else root/p
        if not p.resolve().is_relative_to(root) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Source-bound unchanged stop checkpoint required')
    m,env,state,*_=service.core.restart.unpack(service.core.restart.canonical(saved['runtime']))
    if saved['condition']!='healthy' or saved['isolated'] or saved['unload_authorized'] or not saved['motion_authorized'] or not state.drive.pneumatic_control.release or abs(state.drive.time-2.3)>1e-10:
        raise ValueError('Original guarded 2.3 s failure state required')
    profile=service.timing.Schedule(**saved['profile']);initial=state;energy=service.core.h.accounted(m,state)+env.potential(state.drive.q)
    def command(s):return profile.force(s,length=saved['length'],travel=saved['travel_m'],mass=m.mechanical.hook_mass+m.mechanical.density/2,motion_authorized=True,unload_authorized=False)
    output.mkdir(parents=True);began=time.perf_counter();rows=[];intervals=[];failure=None;first_ready=None
    def record(s):
        row=dict(energy_error_J=service.core.h.accounted(m,s)+env.potential(s.drive.q)-energy,**service.core.observe(m,s,command))
        rows.append(row)
        with (output/'observations.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
    record(state)
    try:
        while state.drive.time<3.3-1e-12:
            if time.perf_counter()-began>600:raise RuntimeError('Settling probe review budget')
            state,row=service.core.stiff.advance(m,env,state,.01,fixed=tuple(saved['fixed']),command=command,clutch_capacity=120.,brake_capacity=None,isolated=False,tolerance=1e-7,maximum_step=.001)
            intervals.append(row);record(state)
            if row['event'] is not None:raise RuntimeError('Unexpected event in powered settling probe: '+row['event'])
            if abs(rows[-1]['energy_error_J'])>1e-5:raise RuntimeError('Global energy gate')
            if ready(rows,saved['length']+saved['travel_m']):first_ready=state.drive.time;break
    except Exception as error:failure=repr(error)
    result=dict(first_sampled_ready_s=first_ready,failure=failure,initial=asdict(initial),final=asdict(state),samples=rows,intervals=intervals,elapsed_s=time.perf_counter()-began,
        source_manifest={**service.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        scope='Reviewed exact-state powered-hold suffix; 200 ms sampled settling gate. Not a full corrected mission or continuous-time bound.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:result[k] for k in ('first_sampled_ready_s','failure','elapsed_s')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checkpoint',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.checkpoint,a.output)
