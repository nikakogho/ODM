"""Prepared E04 simulation, changing the segment mass split only."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import frame_audit, span_disturbance as study, tilt_replay

nominal, digest = study.nominal, study.DIGEST
REGISTER = nominal.register
PRIOR_SHA = '95dbd62f9fdef4b6d53a5d703e87654174dde351e5eda550facbe03b10d0bfac'
PROTOCOL = dict(
    scope='Virtual two-body sensitivity only. Neither posture data nor a wearer model.',
    reference_lower_fraction=.50, changed_lower_fraction=.55,
    cases_kg_sign_dt_s=[[k, 0, .0005 if k <= 100 else .00025] for k in range(60, 121, 10)]
                      + [[k, 1, .00025] for k in (110, 120)],
    preparation='Keep total mass and other inputs. Repeat the original equilibrium and rigid pair solve once per case. Freeze thereafter.',
    comparison='Pair with archived same-step cases. Compare peak sampled lower orientation deviation through first fault, first loss and first fault samples.',
    checks='Original mission and numerical checks. Require identical shifted control and disturbance frames through onset. Keep all failures and both label streams.',
    onset_s=1.5, prefix_frames=76, per_case_s=600, batch_s=1800,
    stop='Nine simulations at most. No retries, adjustments or additional conditions.')


def rebalance(s, kin, target, heights, *, pair, setting):
    setting.update(nominal.span.solve(s, kin, target, pair))
    if not setting['matched']:
        raise ValueError('Start outside the existing equilibrium screen')
    return REGISTER(s, kin, target, heights, pair=pair, setting=setting)


def run(job):
    kg, sign, dt, pair, old = job
    base = json.loads((study.span_replay.TRACES / old['trace_file']).read_bytes())
    study.span_replay.verify_trace(base, old)
    s = nominal.screen
    cfg = deepcopy(base['inputs'])
    cfg['person']['lower_fraction'] = PROTOCOL['changed_lower_fraction']
    cfg = s.inputs.validate(cfg)
    p = s.inputs.p
    d, x, eyes, _ = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    setting = {}
    world = partial(study.Disturbed, pair=pair, setting=setting,
                    amplitude=kg*study.GRAVITY*sign*study.PLAN['equivalent_offset_m'])
    with patch.object(nominal, 'register', rebalance):
        raw = s.run_case(d, x, eyes, cfg, old['name'], 'none', None, dt, world_class=world)
    print(kg, sign, dt, round(raw['elapsed_s'], 2), raw['failure'],
          raw.get('summary', {}).get('fault_code'), flush=True)
    return raw, setting


def prefix(raw):
    frames = [f for f in raw['frames'] if f['elapsed_s'] <= PROTOCOL['onset_s']+1e-9]
    return dict(count=len(frames), sha256=digest(frames))


def changed_only(before, after):
    expected = deepcopy(before)
    expected['person']['lower_fraction'] = PROTOCOL['changed_lower_fraction']
    return (before['person']['lower_fraction'] == PROTOCOL['reference_lower_fraction']
            and digest(after) == digest(expected))


def source():
    hashes, pair, _, refs = study.sources()
    path = study.STUDY/'verified.json'
    prior = json.loads(path.read_bytes())
    if (sha256(path.read_bytes()).hexdigest() != PRIOR_SHA or hashes != prior['hashes']
            or not prior['sources_unchanged'] or study.PLAN['onset_s'] != PROTOCOL['onset_s']):
        raise ValueError('Archived comparison changed')
    for p in (path, Path(__file__), Path(tilt_replay.__file__), Path(frame_audit.__file__),
              Path(nominal.span.__file__), Path(nominal.span.start.__file__)):
        hashes[p.relative_to(study.ROOT).as_posix()] = sha256(p.read_bytes()).hexdigest()
    return hashes, pair, refs, prior


def first_fault(transitions):
    return next((t['sampled_s'] for t in transitions if t['state'][1] != 'NONE'), None)


def first_loss(loads):
    return next((t for t, a, b in loads if min(a, b) == 0), None)


def reduce_case(row, checks, reactions):
    summary = row.get('summary', {})
    audit = summary.get('row_audit', {})
    result = {k: row.get(k) for k in ('input_hash', 'initialization_hash', 'frames_hash',
              'trajectory_hash', 'failure', 'execution_completed', 'transitions', 'numerical_gates')}
    result.update(checks=checks, mission_checks=row['decision']['checks'],
                  first_sensor_fault_s=first_fault(row['transitions']),
                  first_sampled_loss_s=first_loss(reactions.get('time_and_forces_s_N_N', [])),
                  reconstruction={k: v for k, v in reactions.items() if not k.startswith('time_and_')},
                  support={k: audit.get(k) for k in ('minimum_share', 'loss_evaluations',
                           'maximum_utilization', 'initial_wrench_error')},
                  exposure=summary.get('moment_audit'), peak_sampled_rad=None)
    result.update({k: summary.get(k) for k in ('terminal_state', 'fault_code', 'elapsed_time_s',
                   'completed', 'achieved_rise_m')})
    return result


def measure(raw, old, reference):
    row = nominal.baseline.compact(raw)
    row['frames_hash'] = digest(raw['frames'])
    checks = nominal.assess(row, old)
    tips = row.get('summary', {}).get('row_audit', {}).get('local_tips_m')
    reactions = study.reactions(raw, tips) if tips else {}
    result = reduce_case(row, checks, reactions)
    init = raw.get('initialization', {})
    result.update(prefix=prefix(raw), preparation=init.get('initialization_gates'),
                  masses={k: v for k, v in init.get('derived', {}).items() if k.endswith('mass_kg')})
    if not raw['execution_completed']:
        return result
    try:
        result['frame_audit'] = frame_audit.classify(raw)
    except ValueError as exc:
        result['frame_audit'] = dict(error=str(exc))
    frames, samples = raw['frames'], raw['samples'][1:]
    differences = []
    for f, s in zip(frames, samples):
        if f['fault'] != s['fault_code'] or f['phase'] != s['supervisor_state']:
            differences.append(dict(t=f['elapsed_s'], frame=[f['phase'], f['fault']],
                                    sensor=[s['supervisor_state'], s['fault_code']]))
    result.update(label_differences=differences, frame_count=len(frames), sample_count=len(samples),
                  paired_states_match=bool(samples) and len(frames)-len(samples) in (0, 1)
                  and all(f['elapsed_s']==s['elapsed_i2_2c_s'] and f['com_m']==s['com_m']
                          and f['com_velocity_m_per_s']==s['com_velocity_m_per_s']
                          for f, s in zip(frames, samples)))
    result['first_frame_fault_s'] = next((f['elapsed_s'] for f in frames if f['fault']!='NONE'), None)
    stop = min(t for t in [result['first_sensor_fault_s'], result['first_frame_fault_s'],
                            frames[-1]['elapsed_s']] if t is not None)
    angles = [(f['elapsed_s'], tilt_replay.tilt(f['body_state_26'][3:7], reference))
              for f in frames if f['elapsed_s'] <= stop]
    t, angle = max(angles, key=lambda item: item[1])
    result.update(peak_sampled_rad=angle, peak_time_s=t, through_s=stop,
                  first_over_limit_s=next((t for t, a in angles if a > .20), None),
                  initial_rad=angles[0][1])
    return result


def delta(a, b):
    return b-a if a is not None and b is not None else None


def compare(old, new):
    return {k: delta(old.get(k), new.get(k)) for k in
            ('peak_sampled_rad', 'first_sensor_fault_s', 'first_sampled_loss_s', 'achieved_rise_m')}


def validate_new(base, raw, changed, control, kg, sign):
    a = changed['exposure']
    amp = kg*study.GRAVITY*sign*study.PLAN['equivalent_offset_m']
    masses = changed['masses']
    before = base['initialization']['derived']
    return dict(changed_only=changed_only(base['inputs'], raw['inputs']),
                mass_preserved=all(abs(masses.get(k, math.inf)-before[k]-shift)<1e-10
                                   for k, shift in [('lower_mass_kg', .05*kg),
                                                    ('upper_mass_kg', -.05*kg), ('total_mass_kg', 0)]),
                common_prefix=changed['prefix']['count']==PROTOCOL['prefix_frames']
                and changed['prefix']==control['prefix'],
                exposure=bool(a and a['evaluations']==a['expected']==a['derivatives']
                              and a['amplitude_Nm']==amp and a['peak_Nm']==abs(amp)
                              and a['reached_plateau'] and a['clock_error_s']<1e-8
                              and a['impulse_error_Nms']<1e-7),
                paired_states=changed.get('paired_states_match', False),
                paired_loads=changed['reconstruction'].get('max_error_N',math.inf)<1e-8
                and changed['reconstruction'].get('max_delay_s', math.inf)<1e-8)


def report():
    hashes, pair, refs, prior = source()
    reference = tilt_replay.verified(tilt_replay.CHECKPOINT, tilt_replay.CHECKPOINT_SHA)['runtime']['body_state_26'][3:7]
    jobs = [(kg, sign, dt, pair, refs[kg, dt]) for kg, sign, dt in PROTOCOL['cases_kg_sign_dt_s']]
    anchors, archived = {}, {}
    for kg, sign, dt, _, old in jobs:
        if sign:
            record, = [r for r in prior['rows'] if (r['kg'], r['sign'], r['dt_s'])==(kg, sign, dt)]
            archived[kg, sign] = reduce_case(record, record['checks'], record['reactions'])
        else:
            raw = json.loads((study.span_replay.TRACES / old['trace_file']).read_bytes())
            study.span_replay.verify_trace(raw, old)
            anchors[kg] = raw
            control = measure(raw, old, reference)
            if (not control['checks']['matched_start'] or not control['paired_states_match']
                    or control['reconstruction']['max_error_N'] >= 1e-8):
                raise ValueError('Control reconstruction failed')
            archived[kg, sign] = control
    print('Seven archived controls reconciled. Starting nine integrations.', flush=True)
    with ProcessPoolExecutor(max_workers=len(jobs), mp_context=mp.get_context('spawn')) as pool:
        outputs = list(pool.map(run, jobs, timeout=PROTOCOL['batch_s']))
    rows, shifted = [], {}
    for (kg, sign, dt, _, old), (raw, setting) in zip(jobs, outputs, strict=True):
        changed = measure(raw, old, reference)
        if sign == 0:
            shifted[kg] = changed
        checks = validate_new(anchors[kg], raw, changed, shifted[kg], kg, sign)
        original = archived[kg, sign]
        rows.append(dict(kg=kg, sign=sign, dt_s=dt, elapsed_wall_s=raw['elapsed_s'],
                         setting=setting, reference=original, changed=changed,
                         audit=checks, change=compare(original, changed)))
    return dict(protocol=PROTOCOL, hashes=hashes, sources_unchanged=hashes==source()[0],
                prior_disturbance_verified=prior['verified'], rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    data = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        print(data, file=stream)
