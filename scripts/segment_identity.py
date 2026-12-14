"""Can the virtual start distinguish equipment allocation from person allocation?"""
import argparse
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from scripts import carried_middle as middle

primary = middle.replay.primary
inputs = primary.b.nominal.screen.inputs
digest = primary.b.digest
PLAN = dict(people=[60, 110, 120], reference_person=.55, reference_gear=.45,
            alternatives=[.40, .50], stop='Three controls and six pairs. Compare settled inputs only.')


def equivalent(config):
    """Hold each total fixed and express the same segment masses with the reference gear split."""
    person, gear = config['person'], config['equipment']
    lower = person['mass_kg']*person['lower_fraction'] + gear['mass_kg']*gear['lower_fraction']
    alt = deepcopy(config)
    alt['equipment']['lower_fraction'] = PLAN['reference_gear']
    alt['person']['lower_fraction'] = (lower-PLAN['reference_gear']*gear['mass_kg'])/person['mass_kg']
    if not 0 < alt['person']['lower_fraction'] < 1:
        raise ValueError('No interior allocation')
    return alt


def physical(prepared):
    # Remove just the two copies of the input provenance tag. Preserve every state variable.
    scenario, state, eyes, report = prepared
    checkpoint = dict(scenario.checkpoint)
    details = deepcopy(report)
    if checkpoint.pop('engineering_input_sha256') != details['derived'].pop('input_sha256'):
        raise ValueError('Input provenance mismatch')
    return replace(scenario, checkpoint=checkpoint), state, eyes, details


def compare(person, base, reference, equipment):
    config = primary.configuration(base, equipment)
    if config['person'] != dict(mass_kg=person, lower_fraction=PLAN['reference_person']):
        raise ValueError('Wrong virtual person')
    if config['equipment']['lower_fraction'] != PLAN['reference_gear']:
        raise ValueError('Wrong equipment split')
    def prepare(c):
        case = inputs.prepare(*reference, c)
        if not case[-1]['ready'] or case[-1]['derived']['input_sha256'] != inputs.p.digest(c):
            raise ValueError('Unverified start')
        return case
    control = prepare(config)
    rows = []
    for fraction in PLAN['alternatives']:
        original = deepcopy(config)
        original['equipment']['lower_fraction'] = fraction
        alt = equivalent(original)
        a, b = prepare(original), prepare(alt)
        left, right = physical(a), physical(b)
        same = dict(zip(('scenario', 'state', 'eyes', 'report'), (x == y for x, y in zip(left, right, strict=True)),
                        strict=True))
        rows.append(dict(kg=person, equipment_kg=equipment, gear_lower=fraction,
                         alternative_person_lower=alt['person']['lower_fraction'],
                         lower_kg=a[-1]['derived']['lower_mass_kg'], upper_kg=a[-1]['derived']['upper_mass_kg'],
                         input_hash=digest(original), alternative_input_hash=digest(alt),
                         initialization_hash=digest(a[-1]), alternative_initialization_hash=digest(b[-1]),
                         state_matches_control=a[1] == control[1], same=same))
        print(person, fraction, same, flush=True)
    return dict(kg=person, control_input_hash=digest(config), control_initialization_hash=digest(control[-1]),
                pairs=rows)


def report():
    _, _, refs, _, ledger = primary.sources()
    p = inputs.p
    reference = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    groups = []
    for kg in PLAN['people']:
        ref = refs[kg, .00025]
        trace = json.loads((primary.b.study.span_replay.TRACES/ref['trace_file']).read_bytes())
        primary.b.study.span_replay.verify_trace(trace, ref)
        groups.append(compare(kg, trace['inputs'], reference, ledger['retainedKg']))
    return dict(scope=__doc__, protocol=PLAN,
                sources={p.name: sha256(p.read_bytes()).hexdigest() for p in
                         (Path(__file__), Path(inputs.__file__), Path(primary.__file__))},
                groups=groups)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    path = parser.parse_args().output
    if path.exists():
        parser.error('Use a fresh output path')
    payload = json.dumps(report(), indent=2, allow_nan=False)
    with path.open('x', encoding='utf-8', newline='\n') as dest:
        print(payload, file=dest)
