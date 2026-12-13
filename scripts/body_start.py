"""Evaluate initial derivatives at two archived starts without taking a time step."""
import argparse
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from scripts import body_balance as balance

nominal, study = balance.nominal, balance.study
inputs, V, rows = nominal.screen.inputs, nominal.V, nominal.rows
p, ROOT = inputs.p, study.ROOT
BALANCE = ROOT/'project/body-balance.json'
BALANCE_HASH = '0d2e9c15196bfe2ef62dec5d82aaabbe183255571b531c31bae25b2d1cb749b0'
LIMITS = dict(linear_acceleration=.05, angular_acceleration=.05, speed=.005,
              angular_speed=.01, joint_gap=1e-7)


def template():
    """Read the scenario and static endpoint poses. Skip reference settling entirely."""
    scenario = p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json').cable_scenario
    base = scenario.stage09b3_scenario.baseline
    state, _ = p.ascent._load_checkpoint_runtime(base)
    cfg = scenario.raw['termination']
    cable = p.cable.SeriesTerminationCable(base.i22b.i21.a5b.cable,
        float(cfg['axial_stiffness_n_per_m']), float(cfg['axial_damping_n_s_per_m']),
        float(cfg['reference_paid_length_m']))
    a = replace(base.i22b.i21.a5b, cable=cable)
    return replace(base, i22b=replace(base.i22b, i21=replace(base.i22b.i21, a5b=a))), state


def acceleration(body, y, force, torque, wall):
    kernel = V.body_derivative(body, y, lower_force_n=V.add(force, wall.force_n),
                               lower_torque_n_m=V.add(torque, wall.torque_about_lower_n_m))
    d = kernel.derivative
    return dict(linear_acceleration=max(V.norm(d[7:10]), V.norm(d[20:23])),
                angular_acceleration=max(V.norm(d[10:13]), V.norm(d[23:26])),
                joint_gap=kernel.joint_position_gap_m)


def evaluate(model, raw, pair, split, recorded):
    f = raw['frames'][0]
    y = tuple(f['body_state_26'])
    cfg = deepcopy(raw['inputs'])
    cfg['person']['lower_fraction'] = split
    if balance.digest(cfg) != recorded['input_hash'] or f['elapsed_s'] != 0:
        raise ValueError('Input or starting time mismatch')
    # adapt supplies body constants and the existing line law. Its generated pose
    # and paid lengths are discarded. All evaluations use the exact archived y.
    dynamic, state, eyes, masses = inputs.adapt(*model, (), cfg)
    base = dynamic.i22b
    a = base.i21.a5b
    if any(masses[k] != v for k,v in recorded['masses'].items()):
        raise ValueError('Changed mass model')
    kin = V._kinematics(a.body, y)
    force = torque = moment = (0., 0., 0.)
    tensions = {}
    for side, line in f['lines'].items():
        endpoint = state.projectiles[side]
        endpoint.paid_length_m = line['paid_m']
        endpoint.output_omega_rad_per_s = line['output_rad_s']
        r = p.yoke._physical_line_state(a, eyes, side, y, endpoint)
        if (r['tension'] != line['tension_n'] or list(r['fairlead']) != line['eye_m']
                or list(endpoint.p) != line['anchor_m']):
            raise ValueError('Failed to reproduce archived line state')
        tensions[side] = r['tension']
        force = V.add(force, r['lower_force'])
        torque = V.add(torque, r['lower_torque'])
        moment = V.add(moment, V.cross(V.sub(r['fairlead'],kin['com']), r['lower_force']))
    context = p.ascent._context('STAGE_09B3_REBUILT_HOLD', tensions)
    target = rows.transition._contact_wrenches(base, context, y, force, moment)[3]
    audit = raw['summary']['row_audit']
    tips = nominal.span.posed(kin, pair, audit['angle_rad'], audit['translation_m'])
    if balance.digest(tips) != balance.digest(audit['local_tips_m']):
        raise ValueError('Frozen contact registration changed')
    wall, loads, _ = rows.evaluate_rows(base, kin, tips)
    residual = nominal.span.start.measure(base, kin, target, tips)
    initial = acceleration(a.body, y, force, torque, target)
    initial.update(speed=V.norm(kin['com_v']), angular_speed=max(V.norm(kin['wl']),V.norm(kin['wu'])))
    gates = {k:initial[k]<=limit for k,limit in LIMITS.items()}
    if split == .5:
        history = raw['initialization']
        old = history['initial_audit']
        if (initial['linear_acceleration'] != old['maximum_initial_segment_linear_acceleration_m_per_s2']
                or initial['angular_acceleration'] != old['maximum_initial_segment_angular_acceleration_rad_per_s2']
                or gates != history['initialization_gates'] or loads != audit['initial_normals_N']
                or residual['max_wrench_error_si'] != audit['initial_wrench_error']):
            raise ValueError('Original equilibrium did not replay exactly')
    return dict(lower_fraction=split, active_initial=initial, gates=gates,
                active_normal_N=target.normal_n, frozen_normal_N=wall.normal_n,
                frozen_derivative=acceleration(a.body, y, force, torque, wall),
                residual=residual, accepted=all(gates.values()) and residual['matched'])


def report():
    if sha256(BALANCE.read_bytes()).hexdigest() != BALANCE_HASH:
        raise ValueError('Mass comparison changed')
    before, pair, refs, _ = balance.source()
    data = json.loads(BALANCE.read_bytes())
    if data['hashes'] != before or not data['sources_unchanged']:
        raise ValueError('Source mismatch')
    paths = [Path(__file__), BALANCE, Path(inputs.__file__), Path(p.__file__), Path(p.yoke.__file__),
             Path(V.__file__), Path(rows.transition.__file__), Path(rows.__file__), rows.PROTOCOL]
    hashes = {path.relative_to(ROOT).as_posix():sha256(path.read_bytes()).hexdigest() for path in paths}
    model = template()
    results = []
    for kg in (110, 120):
        ref = refs[kg, .00025]
        trial, = [r for r in data['rows'] if (r['kg'],r['sign'],r['dt_s'])==(kg,0,.00025)]
        raw = json.loads((study.span_replay.TRACES/ref['trace_file']).read_bytes())
        study.span_replay.verify_trace(raw, ref)
        if trial['reference']['frames_hash'] != ref['frames_hash']:
            raise ValueError('Control record mismatch')
        original = evaluate(model, raw, pair, .50, trial['reference'])
        frozen = evaluate(model, raw, pair, .55, trial['changed'])
        setting, changed = trial['setting'], trial['changed']
        if setting['max_wrench_error_si'] != changed['support']['initial_wrench_error']:
            raise ValueError('Inconsistent saved wrench')
        saved = dict(lower_fraction=.55, active_initial=None, gates=changed['preparation'],
                     residual={k:setting[k] for k in original['residual']},
                     accepted=all(changed['preparation'].values()) and setting['matched'])
        results.append(dict(kg=kg, frame_hash=ref['initial_frame_hash'], original=original,
                            changed_frozen=frozen, changed_rebalanced_record=saved))
    return dict(scope=__doc__, hashes=hashes, limits=LIMITS,
                wrench_limit_si=rows.LIMITS['initial_wrench_tolerance_si'],
                minimum_share=rows.LIMITS['minimum_row_share'], cases=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        print(data, file=stream)
