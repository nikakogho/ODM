"""Test legacy arm graphics against the recorded shared-spacing lines. No integration."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from scripts import span_replay as replay
from scripts.contact_clearance import along, nearest
from simulation.src.odm_sim import stage08a_multibody_3d as V
from simulation.src.odm_sim.stage09b1_routed_static_harness_3d import _proxy_signed_distance

ROOT = replay.ROOT
PLAN = ROOT/'work/span-proxy-v1/protocol.json'
DATA = ROOT/'project/span-replay.json'
SIDES = ('left', 'right')
EPS = 1e-7


def hashes():
    sources = json.loads(PLAN.read_bytes())['sources'] + [
        PLAN.relative_to(ROOT).as_posix(), 'scripts/contact_clearance.py', 'scripts/span_proxy.py']
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in sources}


def registration(movie):
    legacy = json.loads((ROOT/'simulation/scenarios/stage_09a_harness_geometry_3d.json').read_bytes())
    source = json.loads((ROOT/'simulation/scenarios/stage_08a_multibody_3d.json').read_bytes())
    axes = legacy['coordinate_system']
    joint = source['body']['joint_to_upper_com_local']
    if not (axes['handedness'] == 'right_handed' and axes['quaternion_order'] == 'w_x_y_z'
            and axes['quaternion_maps'] == 'local_to_parent'
            and axes['x_axis'] == 'person right/lateral' and axes['y_axis'] == 'up/vertical'
            and axes['z_axis'] == 'anterior/forward toward the current receiver wall'
            and movie['axes'] == 'World metres. X lateral, Y up, +Z towards wall. Wall reaction along -Z.'
            and movie['quaternions'] == 'Hamilton [w,x,y,z], body-local to world'
            and joint['unit'] == 'm' and movie['source_sha256'] == replay.SUMMARY_SHA
            and movie['source_index'] == replay.SUMMARY):
        raise ValueError('Incompatible coordinate conventions or source')
    arms = {}
    for side in SIDES:
        arm = legacy['body_geometry_proxies'][side+'_arm']
        if not (arm['parent_body'] == 'upper_body' and arm['shape'] == 'capsule_proxy'
                and arm['half_dimensions']['unit'] == arm['center_local']['unit'] == 'm'):
            raise ValueError('Incompatible arm geometry')
        half = arm['half_dimensions']['value']
        if not 0 < half[0] == half[2] <= half[1]:
            raise ValueError('Expected circular section and a vertical shaft')
        arms[side] = (arm['center_local']['value'], half)
    return arms, joint['value']


def classify(gap):
    if not math.isfinite(gap):
        raise ValueError('Nonfinite distance')
    return 'inside' if gap < -EPS else 'outside' if gap > EPS else 'unresolved'


def check_line(line, upper, quat, arm):
    centre, half = arm
    if abs(math.hypot(*quat)-1) > 1e-9 or not all(math.isfinite(v) for p in line for v in p):
        raise ValueError('Invalid rotation or endpoint')
    q = V.quat_normalize(quat)
    local = [V.rotate(V.quat_conjugate(q), V.sub(p, upper)) for p in line]
    radius = half[0]
    axis = [V.add(centre, (0., sign*(half[1]-radius), 0.)) for sign in (-1, 1)]
    closest = nearest(local, axis)
    gap = closest['distance_m']-radius
    world = along(line, closest['line_t'])
    proxy = dict(center_world_m=V.add(upper, V.rotate(q, centre)), orientation_world=q,
                 half_dimensions_m=half, shape='capsule_proxy')
    crosscheck = _proxy_signed_distance(world, proxy)
    if not abs(crosscheck-gap) < 1e-10:
        raise ValueError('Legacy signed distance disagrees')
    # The centre-plane witness is sufficient for overlap but can miss other intersections.
    dy = local[1][1]-local[0][1]
    t = (centre[1]-local[0][1])/dy if dy else None
    plane = None
    if t is not None and 0 <= t <= 1:
        point = along(local, t)
        plane = dict(fraction=t, point_upper_m=point, gap_m=math.dist(point, centre)-radius)
    return dict(gap_m=gap, status=classify(gap), line_fraction=closest['line_t'],
                axis_fraction=closest['route_t'], point_world_m=world, plane=plane,
                legacy_difference_m=abs(gap-crosscheck))


def displayed(frame, side, arms, joint):
    upper, q = frame['upper'], frame['upper_q']
    if not math.dist(V.sub(upper, V.rotate(q, joint)), frame['joint']) < EPS:
        raise ValueError('Replay upper joint is inconsistent')
    return check_line([frame[side+'_eye'], frame[side+'_anchor']], upper, q, arms[side])


def report():
    before = hashes()
    movie = json.loads(DATA.read_bytes())
    arms, joint = registration(movie)
    if replay.report() != movie:
        raise ValueError('Re-export of reviewed raw trajectories differs from replay')
    runs = []
    rounding = difference = 0.
    for run in movie['runs']:
        raw = replay.motion.verified(run['source'], run['sha256'])
        if raw['inputs']['body']['joint_to_upper_com_local_m'] != joint:
            raise ValueError('Incompatible upper joint registration')
        for side in SIDES:
            checks = []
            for index, (f, saved) in enumerate(zip(raw['frames'], run['frames'], strict=True)):
                y = f['body_state_26']
                line = f['lines'][side]
                full = check_line([line['eye_m'], line['anchor_m']], y[13:16], y[16:20], arms[side])
                rounded = displayed(saved, side, arms, joint)
                error = abs(full['gap_m']-rounded['gap_m'])
                if error > EPS or full['status'] != rounded['status']:
                    raise ValueError('Replay rounding changes classification')
                rounding = max(rounding, error)
                difference = max(difference, full['legacy_difference_m'], rounded['legacy_difference_m'])
                checks.append(dict(index=index, t_s=saved['t'], **full))
            counts = {k: sum(x['status'] == k for x in checks) for k in ('inside', 'outside', 'unresolved')}
            planes = sum(x['plane'] is not None and x['plane']['gap_m'] < -EPS for x in checks)
            runs.append(dict(kg=run['person_kg'], side=side, frames=len(checks), counts=counts,
                             plane_witnesses=planes, initial=checks[0],
                             minimum=min(checks, key=lambda x: x['gap_m']),
                             maximum=max(checks, key=lambda x: x['gap_m'])))
    total = sum(r['frames'] for r in runs)
    if total != 7394 or hashes() != before:
        raise ValueError('Incomplete grid or changed source')
    inside = sum(r['counts']['inside'] for r in runs)
    return dict(hashes=before, tolerance_m=EPS, line_frames=total, inside=inside,
                reuse_falsified=bool(inside), maximum_rounding_difference_m=rounding,
                maximum_legacy_difference_m=difference, runs=runs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as fp:
        json.dump(result, fp, indent=2, allow_nan=False)
        fp.write('\n')
    print(result['inside'], result['line_frames'], result['reuse_falsified'])
