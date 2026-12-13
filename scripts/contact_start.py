"""Compare virtual starting states at archived poses, without integrating motion."""
from hashlib import sha256
import json
import math
from pathlib import Path
from types import SimpleNamespace

from scripts import contact_rows as rows
from scripts.motion_replay import verified

ROOT = rows.ROOT
V = rows.V
STUDY = ROOT / 'work/contact-start-v1'
REPLAY = ROOT / 'project/motion-replay.json'
FORWARD = ROOT / 'work/contact-rows-v1/summary.json'
SCENARIO = ROOT / 'simulation/scenarios/integration_i2_supported_transition_3d.json'


def scenario():
    law = json.loads(SCENARIO.read_bytes())['wall_contact']
    return SimpleNamespace(**{name: law[field]['value'] for name, field in [
        ('wall_plane_z_m', 'plane_z'), ('wall_stiffness_n_per_m', 'normal_stiffness'),
        ('wall_damping_n_s_per_m', 'normal_damping'), ('wall_capacity_n', 'normal_capacity'),
        ('wall_half_width_m', 'contact_half_width'), ('wall_half_height_m', 'contact_half_height')]})


def initial(run, s):
    raw = verified(run['source'], run['sha256'])
    f, sample = raw['frames'][0], raw['samples'][0]
    if (f['elapsed_s'] != 0 or raw['dt_s'] != .0005 or sample['elapsed_i2_2c_s'] != 0
            or raw['inputs']['person']['mass_kg'] != run['person_kg']):
        raise ValueError('Initial state mismatch')
    y = f['body_state_26']
    kin = dict(pl=y[:3], ql=V.quat_normalize(y[3:7]), vl=y[7:10], wl=y[10:13], com=f['com_m'])
    point = sample['wall_cop_m']
    n = sample['wall_normal_n']
    force = (0., 0., -n)
    target = SimpleNamespace(normal_n=n, force_n=force,
                             moment_about_com_n_m=V.cross(V.sub(point, kin['com']), force),
                             torque_about_lower_n_m=V.cross(V.sub(point, kin['pl']), force))
    cfg = json.loads(rows.FIXTURE.read_bytes())
    eye = sum(line['eye_m'][1] for line in f['lines'].values())/2
    heights = [eye+offset-cfg['eye_y_m'] for offset in cfg['roller_rows_y_m']]
    tips, _ = rows.calibrate(s, kin, target, heights)
    return kin, target, tips


def shifted(s, kin, tips, normal):
    """Both rows stay engaged here. A common normal shift preserves their force difference."""
    q = kin['ql']
    unshifted = []
    for tip in tips:
        arm = V.rotate(q, tip)
        depth = kin['pl'][2]+arm[2]-s.wall_plane_z_m
        unshifted.append(.5*(s.wall_stiffness_n_per_m*depth
                             + s.wall_damping_n_s_per_m*max(0., rows.tip_velocity(kin, arm))))
    dz = (normal - sum(unshifted))/s.wall_stiffness_n_per_m
    shift = V.rotate(V.quat_conjugate(q), (0., 0., dz))
    pair = [V.add(t, shift) for t in tips]
    wall, loads, _ = rows.evaluate_rows(s, kin, pair)
    if (min(loads) <= 0 or max(loads) >= s.wall_capacity_n/2 or abs(wall.normal_n-normal) > 1e-7):
        raise ValueError('Common shift solution outside two-contact regime')
    return pair


def measure(s, kin, target, tips):
    wall, loads, _ = rows.evaluate_rows(s, kin, tips)
    share = min(loads)/wall.normal_n if wall.normal_n else 0.
    err = rows.wrench_error(wall, target)
    if not math.isfinite(err):
        raise ValueError('Invalid wrench')
    return dict(normal_error_N=wall.normal_n-target.normal_n,
                pitch_error_Nm=wall.moment_about_com_n_m[0]-target.moment_about_com_n_m[0],
                max_wrench_error_si=err, lost=[n == 0 for n in loads], share=share,
                matched=err <= rows.LIMITS['initial_wrench_tolerance_si'] and
                        share >= rows.LIMITS['minimum_row_share'])


def report():
    s = scenario()
    protocol = STUDY/'protocol.json'
    masses = json.loads(protocol.read_bytes())['cases_kg']
    replay = json.loads(REPLAY.read_bytes())
    starts = {r['person_kg']: initial(r,s) for r in replay['runs']}
    forward = json.loads(FORWARD.read_bytes())
    if list(starts) != masses or not forward['retain_for_modelling']:
        raise ValueError('Changed study')
    for r in forward['rows']:
        expected = r['summary']['row_audit']['local_tips_m']
        if max(math.dist(a,b) for a,b in zip(expected, starts[r['kg']][2], strict=True)) > 1e-12:
            raise ValueError('Saved calibration differs')
    cases = []
    shared = starts[90][2]
    for kg, (kin, target, tips) in starts.items():
        t = (kg-60)/60
        line = [V.add(a,V.scale(V.sub(b,a),t)) for a,b in zip(starts[60][2], starts[120][2])]
        settings = dict(calibrated=tips, shared=shared, translated=shifted(s,kin,shared,target.normal_n),
                        linear=line)
        cases.append(dict(kg=kg, results={k:measure(s,kin,target,p) for k,p in settings.items()}))
    inputs = [protocol, Path(__file__), REPLAY, FORWARD, SCENARIO, rows.FIXTURE, Path(rows.__file__)]
    return dict(scope=__doc__, hashes={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
                                       for p in inputs}, cases=cases)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
