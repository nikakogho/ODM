"""Test rigid repositioning of the 90 kg virtual pair at seven archived starts."""
from hashlib import sha256
import json
import math
from pathlib import Path

from scripts import contact_start as start

V, rows = start.V, start.rows
STUDY = start.ROOT/'work/contact-span-v1'


def posed(kin, pair, angle, dz):
    """Rotate around the world X axis through the midpoint, then translate along Z."""
    q = kin['ql']
    turn = V.quat_from_axis_angle((1.,0.,0.), angle)
    mid = V.scale(V.add(*pair), .5)
    def move(t):
        d = V.rotate(q, V.sub(t, mid))
        adjusted = V.add(V.rotate(turn, d), (0.,0.,dz))
        return V.add(mid, V.rotate(V.quat_conjugate(q), adjusted))
    return [move(t) for t in pair]


def balanced_sum(s, kin, pair, angle, target):
    """The trial angles can unload a point. Bracket using the unilateral law."""
    rotated = posed(kin, pair, angle, 0.)
    # The lower bound clears both tips. At the upper bound the closer tip
    # alone supplies at least the target from elasticity, below its force cap.
    first = min(s.wall_plane_z_m-kin['pl'][2]-V.rotate(kin['ql'], t)[2] for t in rotated)
    lo, hi = first-1e-9, first+2*target.normal_n/s.wall_stiffness_n_per_m+1e-9
    if not 0 < target.normal_n < s.wall_capacity_n/2:
        raise ValueError('Force outside the search bracket')
    for _ in range(47):
        dz = (lo+hi)/2
        tips = posed(kin, pair, angle, dz)
        wall, loads, _ = rows.evaluate_rows(s, kin, tips)
        if wall.normal_n < target.normal_n:
            lo = dz
        else:
            hi = dz
    pitch = wall.moment_about_com_n_m[0]-target.moment_about_com_n_m[0]
    return pitch, tips, loads, dz


def solve(s, kin, target, pair, bound=.02):
    lo, hi = -bound, bound
    left, right = [balanced_sum(s, kin, pair, a, target)[0] for a in (lo, hi)]
    if left*right > 0:
        return dict(matched=False, reason='Pitch root not bracketed')
    for _ in range(49):
        angle = (lo+hi)/2
        pitch, tips, loads, dz = balanced_sum(s, kin, pair, angle, target)
        if abs(pitch) < 1e-10:
            break
        if left*pitch > 0:
            lo, left = angle, pitch
        else:
            hi = angle
    result = start.measure(s, kin, target, tips)
    distance_error = abs(math.dist(*tips) - math.dist(*pair))
    if distance_error > 1e-12 or not 0 < min(loads) <= max(loads) < s.wall_capacity_n/2:
        result['matched'] = False
    return dict(result,angle_rad=angle,translation_m=dz,distance_error_m=distance_error)


def report():
    scenario = start.scenario()
    runs = json.loads(start.REPLAY.read_bytes())['runs']
    states = {r['person_kg']:start.initial(r,scenario) for r in runs}
    pair = states[90][2]
    results = [dict(kg=kg, **solve(scenario,kin,target,pair)) for kg,(kin,target,_) in states.items()]
    inputs = [STUDY/'protocol.json', Path(__file__), Path(start.__file__), Path(rows.__file__),
              start.REPLAY, rows.FIXTURE, start.SCENARIO]
    return dict(scope=__doc__, hashes={p.relative_to(start.ROOT).as_posix():sha256(p.read_bytes()).hexdigest()
                                       for p in inputs}, cases=results)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
