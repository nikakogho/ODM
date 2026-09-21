"""Prepare and independently resume a constant-command explicit-state witness.

Invoke prepare and resume in separate Python processes. The resumed state is
compared with an uninterrupted in-process execution of the same split schedule.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import explicit_receiver_checkpoint as cp,carrier_person_backend as backend,finite_transfer_metrics as metrics


def advance(model,state,doc,settings,duration,evaluate):
    d=model.base.drive_size;cmd=doc['command']
    return cp.motion.advance(model,state,duration,mechanical=model.base.drive.mechanical,base=evaluate,
        heat_indices=np.r_[np.arange(d-9,d),model.size-2,model.size-1],friction_heat_indices=(d-2,d-1),
        duty_policy=lambda t,z:float(cmd['duty']),capacity_policy=lambda t,z:tuple(map(float,cmd['capacities_Nm'])),
        **{key:cmd[key] for key in ('connected','isolated','dump')},
        maximum_step=min(settings['maximum_step_s'],duration),tolerance=settings['tolerance'],method=settings['method'])


def file_hash(path):return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','resume'))
    p.add_argument('--design',type=Path);p.add_argument('--input',type=Path);p.add_argument('--prepared',type=Path)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    if a.mode=='prepare' and (a.design is None or a.input is None or a.prepared is not None):p.error('Prepare requires design and input only')
    if a.mode=='resume' and (a.prepared is None or a.design is not None or a.input is not None):p.error('Resume requires prepared directory only')
    source_before=cp.source_snapshot();start=time.perf_counter();evaluate=cp.initial.receiver.evaluator(backend.evaluator())
    input_files=[a.design,a.input] if a.mode=='prepare' else [a.prepared/name for name in ('summary.json','checkpoint.json','expected-state.json')]
    input_hashes={str(path.resolve()):file_hash(path) for path in input_files}
    a.output.mkdir(parents=True)
    try:
        if a.mode=='prepare':
            model,design=cp.inputs.parse(a.design.read_bytes());y,_,doc=cp.initial.parse(a.input.read_bytes(),model)
            if len(model.base.person.segments)!=2:raise ValueError('Current dimensional witness requires two person segments')
            settings=dict(method='Radau',tolerance=1e-8,maximum_step_s=.00005)
            cmd=doc['command'];switches={key:cmd[key] for key in ('connected','isolated','dump')}
            reference=cp.initial.receiver.evaluate(model,y,float(cmd['duty']),tuple(cmd['capacities_Nm']),**switches)[1]['accounted']
            initial_state=cp.motion.State(tuple(map(float,y)))
            whole,whole_report=advance(model,initial_state,doc,settings,.002,evaluate)
            first,first_report=advance(model,initial_state,doc,settings,.001,evaluate)
            packet=cp.pack(design,doc,first,settings,reference)
            (a.output/'checkpoint.json').write_text(cp.canonical(packet),encoding='utf-8')
            expected,second_report=advance(model,first,doc,settings,.001,evaluate)
            (a.output/'expected-state.json').write_text(cp.canonical(asdict(expected)),encoding='utf-8')
            (a.output/'whole-state.json').write_text(cp.canonical(asdict(whole)),encoding='utf-8')
            errors=metrics.compare_temporal_states(model.base.drive.mechanical,whole.physical,expected.physical)
            checks=dict(energy=all(abs(row['energy_error'])<1e-6 for row in (whole_report,first_report,second_report)),
                split_dimensions=all(value<metrics.LIMITS[key] for key,value in errors.items()),
                first_clock=first.time==.001,final_clocks=whole.time==expected.time==.002)
            report=dict(mode='prepare',checks=checks,checkpoint_sha256=file_hash(a.output/'checkpoint.json'),
                expected_sha256=file_hash(a.output/'expected-state.json'),split_dimensional_errors=errors,
                energy_reference_J=reference,first_report=first_report,second_report=second_report,whole_report=whole_report)
        else:
            prepared=json.loads((a.prepared/'summary.json').read_text())
            if prepared.get('passed') is not True or prepared.get('mode')!='prepare' or prepared['source_manifest']!=source_before:
                raise ValueError('Passing unchanged-source preparation required')
            for name,key in (('checkpoint.json','checkpoint_sha256'),('expected-state.json','expected_sha256')):
                if file_hash(a.prepared/name)!=prepared[key]:raise ValueError('Prepared witness content changed')
            model,state,doc,settings,reference,_=cp.unpack((a.prepared/'checkpoint.json').read_bytes())
            if state.time!=.001:raise ValueError('This witness resumes the actual 1 ms checkpoint')
            resumed,interval_report=advance(model,state,doc,settings,.001,evaluate)
            expected_bytes=(a.prepared/'expected-state.json').read_bytes()
            actual_bytes=cp.canonical(asdict(resumed)).encode()
            expected=cp.state_from(json.loads(expected_bytes))
            errors=metrics.compare_temporal_states(model.base.drive.mechanical,expected.physical,resumed.physical)
            cmd=doc['command']
            _,physical=cp.initial.receiver.evaluate(model,resumed.physical,float(cmd['duty']),tuple(cmd['capacities_Nm']),
                **{key:cmd[key] for key in ('connected','isolated','dump')})
            original_error=physical['accounted']+resumed.numerical_defect-resumed.projection_work-reference
            checks=dict(exact_canonical_state=actual_bytes==expected_bytes,energy=abs(original_error)<1e-6,
                interval_energy=abs(interval_report['energy_error'])<1e-6,clock=resumed.time==.002)
            (a.output/'resumed-state.json').write_text(actual_bytes.decode(),encoding='utf-8')
            report=dict(mode='resume',checks=checks,dimensional_errors=errors,original_energy_error_J=original_error,
                expected_state_sha256=hashlib.sha256(expected_bytes).hexdigest(),actual_state_sha256=hashlib.sha256(actual_bytes).hexdigest(),
                interval_report=interval_report)
        checks.update(sources_unchanged=source_before==cp.source_snapshot(),inputs_unchanged=all(file_hash(Path(path))==value for path,value in input_hashes.items()))
        report.update(passed=all(checks.values()),source_manifest=source_before,input_hashes=input_hashes,elapsed_s=time.perf_counter()-start,
            scope='Source/runtime-bound explicit-state constant-command restart witness over 2 ms. Exact resumed canonical state is a same-schedule replay claim, not physical validation, arbitrary command history or long-duration control.')
        (a.output/'summary.json').write_text(cp.canonical(report),encoding='utf-8')
        print({key:report[key] for key in ('mode','passed','checks','elapsed_s')})
        if not report['passed']:raise RuntimeError('Explicit receiver restart witness failed')
    except Exception as error:
        (a.output/'failure.json').write_text(cp.canonical(dict(error=repr(error))),encoding='utf-8')
        raise
