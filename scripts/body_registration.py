"""Cross two stored registrations at each prepared pose. No climb or new fit."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from scripts import body_start as source

balance, nominal, rows, V = source.balance, source.nominal, source.rows, source.V
ROOT, p, inputs = source.ROOT, source.p, source.inputs
digest = balance.digest


def require_match(report, expected):
    if digest(report) != expected or not report['ready']:
        raise ValueError('Preparation did not reproduce the recorded initialization')


def restore(reference, raw, trial):
    """Read the original pose, reconstruct only the changed equilibrium."""
    old = trial['reference']
    report = raw['initialization']
    require_match(report, old['initialization_hash'])
    dynamic, state, eyes, _ = inputs.adapt(*reference, raw['inputs'])
    f = raw['frames'][0]
    state.body_state_26 = tuple(f['body_state_26'])
    for side, line in f['lines'].items():
        endpoint = state.projectiles[side]
        endpoint.paid_length_m = line['paid_m']
        endpoint.output_omega_rad_per_s = line['output_rad_s']
    cfg = deepcopy(raw['inputs'])
    cfg['person']['lower_fraction'] = .55
    changed = trial['changed']
    if digest(cfg) != changed['input_hash']:
        raise ValueError('Changed model input')
    rebuilt = inputs.prepare(*reference, cfg)
    require_match(rebuilt[3], changed['initialization_hash'])
    return (dynamic, state, eyes, report), rebuilt


def equilibrium(prepared, fraction, pair, setting):
    dynamic, state, eyes, report = prepared
    base = dynamic.i22b
    a = base.i21.a5b
    y = tuple(state.body_state_26)
    kin = V._kinematics(a.body, y)
    force = torque = moment = (0., 0., 0.)
    tensions = {}
    for side in ('left','right'):
        r = p.yoke._physical_line_state(a, eyes, side, y, state.projectiles[side])
        tensions[side] = r['tension']
        force = V.add(force, r['lower_force'])
        torque = V.add(torque, r['lower_torque'])
        moment = V.add(moment, V.cross(V.sub(r['fairlead'], kin['com']), r['lower_force']))
    context = p.ascent._context('STAGE_09B3_REBUILT_HOLD', tensions)
    target = rows.transition._contact_wrenches(base, context, y, force, moment)[3]
    initial = source.acceleration(a.body, y, force, torque, target)
    audit = report['initial_audit']
    if (initial['linear_acceleration'] != audit['maximum_initial_segment_linear_acceleration_m_per_s2']
            or initial['angular_acceleration'] != audit['maximum_initial_segment_angular_acceleration_rad_per_s2']):
        raise ValueError('Initial derivative mismatch')
    # Each registration belongs to its own starting pose. Convert once, then
    # carry precisely those local body points to the opposite prepared pose.
    tips = nominal.span.posed(kin, pair, setting['angle_rad'], setting['translation_m'])
    if 'local_tips_m' in setting and digest(tips) != digest(setting['local_tips_m']):
        raise ValueError('Original registration changed')
    return dict(fraction=fraction, base=base, y=y, kin=kin, target=target, tips=tips, force=force,
                torque=torque, initial=initial, initialization_hash=digest(report))


def compare(pose, registration):
    s, kin, target = pose['base'], pose['kin'], pose['target']
    tips = registration['tips']
    wall, loads, _ = rows.evaluate_rows(s, kin, tips)
    residual = nominal.span.start.measure(s, kin, target, tips)
    acc = source.acceleration(s.i21.a5b.body, pose['y'], pose['force'], pose['torque'], wall)
    # evaluate_rows assigns zero whenever the corresponding depth is nonpositive.
    valid = min(loads)>0 and max(loads)<s.wall_capacity_n/2
    return dict(registration=registration['fraction'], loads_N=loads, residual=residual,
                initial_derivative=acc, both_unsaturated_and_loaded=valid,
                accepted=valid and residual['matched'])


def cross(kg, pair, trial, raw, prepared):
    settings = raw['summary']['row_audit'], trial['setting']
    states = [equilibrium(r, fraction, pair, setting)
              for r,fraction,setting in zip(prepared, (.5,.55), settings, strict=True)]
    result = []
    for i, state in enumerate(states):
        target = state['target']
        comparisons = [compare(state, registration) for registration in states]
        original = comparisons[i]
        if not original['accepted']:
            raise ValueError('Original registration lost')
        if i == 0:
            if (original['loads_N'] != settings[i]['initial_normals_N'] or
                    original['residual']['max_wrench_error_si'] != settings[i]['initial_wrench_error']):
                raise ValueError('Original contact loads mismatch')
        elif any(v != settings[i][key] for key,v in original['residual'].items()):
            raise ValueError('Rebalanced contact residuals differ')
        result.append(dict(kg=kg, prepared=state['fraction'], initialization_hash=state['initialization_hash'],
                           active_initial=state['initial'], target_N=target.normal_n,
                           target_pitch_Nm=target.moment_about_com_n_m[0],
                           body_state_26=state['y'], centre_m=state['kin']['com'],
                           own_local_tips_m=state['tips'], comparisons=comparisons))
    return result


def report():
    if sha256(source.BALANCE.read_bytes()).hexdigest() != source.BALANCE_HASH:
        raise ValueError('Changed archive')
    before, pair, refs, _ = balance.source()
    data = json.loads(source.BALANCE.read_bytes())
    if data['hashes'] != before or not data['sources_unchanged']:
        raise ValueError('Source mismatch')
    files = [Path(__file__), source.BALANCE, Path(source.__file__), Path(p.__file__), Path(p.yoke.__file__),
             Path(inputs.__file__), Path(rows.__file__), Path(rows.transition.__file__), Path(V.__file__),
             rows.PROTOCOL, p.ROOT/'scenarios/stage_12a1_shared_timeline.json']
    hashes = {f.relative_to(ROOT).as_posix():sha256(f.read_bytes()).hexdigest() for f in files}
    reference = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))[:3]
    results = []
    for kg in (110,120):
        trial, = [r for r in data['rows'] if (r['kg'],r['sign'],r['dt_s']) == (kg,0,.00025)]
        ref = refs[kg,.00025]
        raw = json.loads((source.study.span_replay.TRACES/ref['trace_file']).read_bytes())
        source.study.span_replay.verify_trace(raw,ref)
        prepared = restore(reference,raw,trial)
        print(kg, 'initialization matched', flush=True)
        results.extend(cross(kg,pair,trial,raw,prepared))
    return dict(scope=__doc__, hashes=hashes, minimum_share=rows.LIMITS['minimum_row_share'],
                wrench_limit_si=rows.LIMITS['initial_wrench_tolerance_si'], cases=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    data = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        print(data, file=stream)
