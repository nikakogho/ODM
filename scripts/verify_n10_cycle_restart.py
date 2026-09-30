"""Fresh-process isolated tail replay at the actual adaptive completion clock."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from scripts import continue_n10_service_cycle as cycle,verify_n10_sink_restart as held,n10_replay_contract as contract


def validate(doc,cp):
    if doc['passed'] is not True or not all(doc['checks'].values()) or doc['failure'] is not None or doc['terminal'] is not None:
        raise ValueError('Complete passing cycle required')
    for key in ('profile','transfer','source_manifest','parent_checkpoint_sha256','physical_energy_reference_J','initial_thermal_offset_J','controller_loss_fraction'):
        if cp[key]!=doc[key]:raise ValueError('Matching actual checkpoint provenance required: '+key)
    raw=cp['transfer'];p=cycle.absolute.Schedule(**cp['profile'])
    t=cycle.transfer_timing.Transfer(p,raw['unload_at_s'],raw['isolated_at_s'],raw['allowance_s'])
    if raw['profile']!=cp['profile'] or not cp['isolated'] or t.isolated_at_s is None or abs(cp['completion_time_s']-t.completion)>1e-10 or abs(doc['end_s']-t.completion)>1e-10:
        raise ValueError('Actual full-hold completion required')
    return t


def run(directory,output):
    if output.exists():raise ValueError('Fresh restart receipt required')
    began=time.perf_counter();before=cycle.sources()
    paths=(directory/'summary.json',directory/'isolation.json')
    doc,cp=[json.loads(p.read_bytes()) for p in paths];transfer=validate(doc,cp)
    historical=cycle.provenance.verify(doc['source_manifest'])
    m,env,state,_,_,energy=cycle.core.restart.unpack(cycle.core.restart.canonical(cp['runtime']))
    if abs(state.drive.time-transfer.isolated_at_s)>1e-10 or not state.drive.isolated:
        raise ValueError('Actual isolation state required')
    if abs(energy+cp['initial_thermal_offset_J']-cp['physical_energy_reference_J'])>1e-8:
        raise ValueError('Unbroken energy origin required')
    jacobian=contract.settings(doc,cp)
    grid=None if cp['controller']!='integral' else (cp['profile']['start_s'],cp['controller_sample_index'],cp['controller_parameters']['sample_s'])
    final,result=held.tail(m,env,state,end_s=transfer.completion,fixed=tuple(cp['fixed']),tolerance=cp['tolerance'],mechanical_jacobian=jacobian,controller_grid=grid)
    exact=cycle.core.restart.canonical(asdict(final))==cycle.core.restart.canonical(doc['final'])
    result.update(passed=exact and before==cycle.sources(),exact_uninterrupted_match=exact,sources_unchanged=before==cycle.sources(),
        elapsed_s=time.perf_counter()-began,source_manifest=before,initial_thermal_offset_J=cp['initial_thermal_offset_J'],accepted_historical_controller_sources=historical,
        mechanical_jacobian=jacobian,controller_grid=grid,final_state=asdict(final),expected_final_sha256=hashlib.sha256(cycle.core.restart.canonical(doc['final']).encode()).hexdigest(),evidence_manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (*paths,Path(__file__),Path(held.__file__),Path(contract.__file__))},
        scope='Fresh-process isolated tail at actual adaptive completion; exact all-state endpoint. Not every-phase replay, endurance or physical qualification.')
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('source_manifest','evidence_manifest','final_state')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raise SystemExit(0 if run(a.directory,a.output)['passed'] else 1)
