"""Source/runtime-bound constant-command receiver/person checkpoint.

Integrity hashes detect drift/corruption, not malicious re-signing or proof of
physical history. This format owns the original reference and full ledgers.
"""
from dataclasses import asdict, fields
import hashlib
import json
from pathlib import Path
import numpy as np
from scripts import receiver_initial_state as initial, receiver_design_inputs as inputs, artifact_json
from scripts import person_event_continuation as motion
from scripts.component_layout_inputs import exact, unique
from scripts.run_selected_regression import sources
from scripts.ale_port_checkpoint import runtime

ROOT=Path(__file__).resolve().parents[1]


def source_snapshot():
    return {Path(path).relative_to(ROOT).as_posix():digest for path,digest in sources().items()}


def canonical(value):
    return json.dumps(artifact_json.normalize(value),sort_keys=True,separators=(',',':'),allow_nan=False)


def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()


def state_from(value):
    exact(value,tuple(field.name for field in fields(motion.State)))
    if not isinstance(value['physical'],list) or not isinstance(value['events'],list) or len(value['events'])>10000:
        raise ValueError('Explicit bounded state/event arrays required')
    state=dict(value);state['physical']=tuple(value['physical']);events=[]
    for event in value['events']:
        if not isinstance(event,dict) or any(not isinstance(event.get(key),list) for key in ('ports','before','after','capacities')):
            raise ValueError('Typed event arrays required')
        events.append({**event,**{key:tuple(event[key]) for key in ('ports','before','after','capacities')}})
    state['events']=tuple(events)
    if value['modes'] is not None:
        if not isinstance(value['modes'],list):raise ValueError('Explicit mode array required')
        state['modes']=tuple(value['modes'])
    result=motion.State(**state);motion.validate_state(result)
    if result.time>0 and result.modes is None:raise ValueError('Running checkpoint requires retained modes')
    if abs(sum(event['projection_work'] for event in result.events)-result.projection_work)>1e-12:
        raise ValueError('Projection ledger must agree with retained events')
    return result


def validate(payload):
    exact(payload,('schema','backend','design','initial','state','settings','energy_reference_J','sources','runtime'))
    if payload['schema']!='explicit-receiver-held-command-v1' or payload['backend']!='compiled-receiver-v1':
        raise ValueError('Explicit receiver checkpoint/backend required')
    if payload['sources']!=source_snapshot() or payload['runtime']!=runtime():
        raise ValueError('Exact source set and runtime required')
    model,_=inputs.parse(canonical(payload['design']).encode())
    origin,_,doc=initial.parse(canonical(payload['initial']).encode(),model)
    state=state_from(payload['state']);initial.describe(model,state.physical)
    settings=payload['settings'];exact(settings,('method','tolerance','maximum_step_s'))
    tolerance=initial.scalar(settings['tolerance']);step=initial.scalar(settings['maximum_step_s'])
    if settings['method']!='Radau' or not 1e-12<=tolerance<=1e-6 or not 0<step<=.005:
        raise ValueError('Supported bounded numerical policy required')
    reference=initial.scalar(payload['energy_reference_J']);command=doc['command']
    caps=tuple(map(float,command['capacities_Nm']));switches={key:command[key] for key in ('connected','isolated','dump')}
    if any(event['capacities']!=caps for event in state.events):
        raise ValueError('Held-command checkpoint cannot import different capacity history')
    if state.time==0 and (not np.array_equal(origin,state.physical) or state.numerical_defect!=0. or state.projection_work!=0.):
        raise ValueError('Zero-clock checkpoint must retain its exact original reference')
    _,before=initial.receiver.evaluate(model,origin,float(command['duty']),caps,**switches)
    if state.modes is None:
        _,current=initial.receiver.evaluate(model,state.physical,float(command['duty']),caps,**switches)
    else:
        d=model.base.drive_size
        _,current=motion.interval.phase.evaluate(model,state.physical,float(command['duty']),caps,
            mechanical=model.base.drive.mechanical,base=initial.receiver.evaluate,
            friction_heat_indices=(d-2,d-1),modes=state.modes,**switches)
    if abs(before['accounted']-reference)>1e-6 or abs(current['accounted']+state.numerical_defect-state.projection_work-reference)>1e-6:
        raise ValueError('Original-reference accounted-energy check failed')
    return model,state,doc,settings,reference


def pack(design,initial_doc,state,settings,energy_reference):
    payload=artifact_json.normalize(dict(schema='explicit-receiver-held-command-v1',backend='compiled-receiver-v1',
        design=design,initial=initial_doc,state=asdict(state),settings=settings,energy_reference_J=energy_reference,
        sources=source_snapshot(),runtime=runtime()))
    validate(payload)
    return dict(payload=payload,sha256=digest(payload))


def unpack(raw):
    if not isinstance(raw,bytes) or len(raw)>16777216:raise ValueError('Bounded checkpoint JSON bytes required')
    try:
        doc=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
            parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite checkpoint JSON required')))
    except (UnicodeError,RecursionError) as error:
        raise ValueError('Bounded UTF-8 checkpoint JSON required') from error
    exact(doc,('payload','sha256'))
    if not isinstance(doc['sha256'],str) or doc['sha256']!=digest(doc['payload']):
        raise ValueError('Checkpoint integrity mismatch')
    return (*validate(doc['payload']),doc['payload'])
