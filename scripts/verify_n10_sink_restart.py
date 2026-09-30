"""Fresh-process replay of the entire isolated tail of a passing sink mission."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from scripts import run_n10_sink_service as service


def tail(m,env,state,*,end_s,fixed,tolerance,mechanical_jacobian='finite',controller_grid=None):
    if not state.drive.isolated or not state.drive.time<end_s or tolerance not in (1e-7,1e-8):
        raise ValueError('Actual isolated state and later finite endpoint required')
    if mechanical_jacobian not in ('finite','fixed-bank'):raise ValueError('Qualified Jacobian method required')
    if controller_grid is not None:
        epoch,index,period=controller_grid
        if type(index) is not int or index<0 or period!=.01 or epoch<0:raise ValueError('Saved 10 ms absolute control clock required')
        if not state.drive.time-1e-12<=epoch+index*period<=state.drive.time+period+1e-12:raise ValueError('Next saved control tick required')
    start=state.drive.time;intervals=[]
    while state.drive.time<end_s-1e-12:
        now=state.drive.time
        end=min(end_s,now+.01)
        if controller_grid is not None:
            if now>=epoch+index*period-1e-12:index+=1
            end=min(end,epoch+index*period)
        state,row=service.core.stiff.advance(m,env,state,end-now,fixed=fixed,
            command=lambda s:0.,clutch_capacity=0.,brake_capacity=None,isolated=True,
            tolerance=tolerance,maximum_step=.001,mechanical_jacobian=mechanical_jacobian)
        intervals.append(row)
        if row['event'] and row['event'].startswith(('brake_','clutch_')):
            state,_=service.core.events.transition(m,env,state,row['event'],caps=(0.,None),fixed=fixed,
                request=0.,isolated=True,bracket_s=1e-8 if tolerance==1e-7 else 5e-9)
        elif row['event']:raise ValueError('Unexpected terminal/electrical event in held tail')
        if state.drive.time<=now or len(intervals)>1000:raise RuntimeError('Held-tail progress gate')
        if abs(row['energy_error_J'])>1e-5:raise RuntimeError('Held-tail energy gate')
    return state,dict(start_s=start,end_s=state.drive.time,intervals=len(intervals),
        maximum_interval_energy_error_J=max(abs(r['energy_error_J']) for r in intervals))


def run(directory,output):
    if output.exists():raise ValueError('Fresh output required')
    before=service.sources();began=time.perf_counter()
    source=directory/'summary.json';checkpoint=directory/'isolation.json'
    doc=json.loads(source.read_bytes());cp=json.loads(checkpoint.read_bytes())
    if doc['passed'] is not True or not all(doc['checks'].values()) or doc['failure'] is not None or doc['terminal'] is not None:
        raise ValueError('Complete passing sink mission required')
    if doc['source_manifest']!=before or cp['source_manifest']!=before:
        raise ValueError('Current source-bound checkpoints required')
    if cp['condition']!=doc['condition'] or cp['profile']!=doc['profile'] or not cp['isolated']:
        raise ValueError('Matching physical condition/profile/isolation required')
    m,env,state,_,_,energy=service.core.restart.unpack(service.core.restart.canonical(cp['runtime']))
    profile=service.timing.Schedule(**cp['profile'])
    if not state.drive.isolated or state.drive.time<profile.isolation_request-1e-12:
        raise ValueError('Actual isolation phase required')
    if abs(energy+cp['initial_thermal_offset_J']-cp['physical_energy_reference_J'])>1e-8:
        raise ValueError('Physical initial thermal offset lost in restart')
    final,result=tail(m,env,state,end_s=profile.end,fixed=tuple(cp['fixed']),tolerance=cp['tolerance'])
    exact=service.core.restart.canonical(asdict(final))==service.core.restart.canonical(doc['final'])
    result.update(passed=exact and before==service.sources(),exact_uninterrupted_match=exact,
        sources_unchanged=before==service.sources(),elapsed_s=time.perf_counter()-began,
        initial_thermal_offset_J=cp['initial_thermal_offset_J'],source_manifest=before,
        evidence_manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,checkpoint,Path(__file__))},
        scope='Fresh-process entire isolated hold tail; exact final-state comparison. Not full mission replay or every-phase restart qualification.')
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('source_manifest','evidence_manifest')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();raise SystemExit(0 if run(a.directory,a.output)['passed'] else 1)
