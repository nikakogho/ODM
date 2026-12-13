"""Two virtual postures on the frozen replay, with no dynamics or physical fit model."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from scripts.contact_clearance import nearest
from simulation.src.odm_sim import stage08a_multibody_3d as V

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'work/articulated-overlay-v1/protocol.json'
SOURCE = json.loads(PLAN.read_bytes())['source']
SIDES = ('left', 'right')
POSES = ('closer', 'wider')
JOINT = (0., -.28, 0.)
TOL = 1e-7

# Numerical facts from Google DeepMind dm_control humanoid, Apache 2.0.
# The pinned model, licence and transformation assumptions are in the protocol.
WAIST = (-.01, 0., -.26)
WAIST_Q = (1., 0., -.002, 0.)
PIVOT = V.add(WAIST, V.rotate(WAIST_Q, (0., 0., .065)))


def parameters(side):
    s = 1 if side == 'left' else -1
    return dict(shoulder=(0., s*.17, .06), elbow=(.18, s*.18, -.18), hand=(.18, -s*.18, .18),
                axes=((2., -s, 1.), (0., s, 1.), (0., -1., -s)),
                upper_arm=((0., 0., 0.), (.16, s*.16, -.16), .04),
                forearm=((.01, -s*.01, .01), (.17, -s*.17, .17), .031), hand_radius=.04)


def angles(side, pose):
    b = math.atan(1/math.sqrt(2))
    sign = 1 if side == 'right' else -1
    return sign*{'closer': math.pi/4, 'wider': 0.}[pose], -sign*b, -b


def verify_source():
    """Optional in-memory upstream check. No network access for replay or unit tests."""
    for field in ('license', 'model'):
        with urlopen(SOURCE[field], timeout=20) as stream:
            raw = stream.read()
        if sha256(raw).hexdigest() != SOURCE[field+'_sha256']:
            raise ValueError('Unexpected '+field+' digest')
    tree = ET.fromstring(raw)
    torso = tree.find(".//body[@name='torso']")

    def vec(item, key):
        return tuple(map(float, item.attrib[key].split()))

    waist = torso.find("body[@name='lower_waist']")
    if (vec(waist, 'pos') != WAIST or vec(waist, 'quat') != WAIST_Q
            or any(vec(waist.find(f"joint[@name='abdomen_{axis}']"), 'pos') != (0., 0., .065)
                   for axis in 'yz')):
        raise ValueError('Waist registration changed')
    for side in SIDES:
        p = parameters(side)
        upper = torso.find(f"body[@name='{side}_upper_arm']")
        fore = upper.find(f"body[@name='{side}_lower_arm']")
        hand = fore.find(f"body[@name='{side}_hand']")
        hinges = upper.findall('joint') + fore.findall('joint')
        for part, body in zip(('shoulder', 'elbow', 'hand'), (upper, fore, hand), strict=True):
            if vec(body, 'pos') != p[part] or 'quat' in body.attrib:
                raise ValueError('Arm rest geometry changed')
        for hinge, axis, a, b in zip(hinges, p['axes'], *[angles(side, pose) for pose in POSES], strict=True):
            lo, hi = vec(hinge, 'range')
            if (vec(hinge, 'axis') != axis or 'pos' in hinge.attrib
                    or any(not lo <= math.degrees(x) <= hi for x in (a, b))):
                raise ValueError('Hinge mismatch')
        for part, body in [('upper_arm', upper), ('forearm', fore)]:
            geom = body.find('geom')
            a, b, radius = p[part]
            if vec(geom, 'fromto') != a+b or vec(geom, 'size')[0] != radius:
                raise ValueError('Arm shape changed')
        if hand.find('geom').get('type') != 'sphere' or vec(hand.find('geom'), 'size')[0] != p['hand_radius']:
            raise ValueError('Unexpected hand')


def replay_point(point):
    # Native +Y is left. Reflect positions only, after all native joint rotations.
    x, y, z = V.sub(point, PIVOT)
    return V.add(JOINT, (-y, z, x))


def arm(side, pose):
    p = parameters(side)
    a, b, c = (V.quat_from_axis_angle(axis, angle)
               for axis, angle in zip(p['axes'], angles(side, pose), strict=True))
    shoulder_q = V.quat_mul(a, b)
    elbow_q = V.quat_mul(shoulder_q, c)
    shoulder = p['shoulder']
    elbow = V.add(shoulder, V.rotate(shoulder_q, p['elbow']))
    hand = replay_point(V.add(elbow, V.rotate(elbow_q, p['hand'])))
    parts = {}
    for part, origin, q in [('upper_arm', shoulder, shoulder_q), ('forearm', elbow, elbow_q)]:
        start, end, radius = p[part]
        axis = [replay_point(V.add(origin, V.rotate(q, point))) for point in (start, end)]
        parts[part] = dict(axis=axis, radius_m=radius)
    parts['hand'] = dict(axis=[hand, hand], radius_m=p['hand_radius'])
    return dict(shoulder=replay_point(shoulder), elbow=replay_point(elbow), hand_centre=hand, parts=parts)


def poses():
    result = {pose: {side: arm(side, pose) for side in SIDES} for pose in POSES}
    for pair in result.values():
        for name in ('shoulder', 'elbow', 'hand_centre'):
            x, y, z = pair['right'][name]
            if x <= 0 or math.dist((-x, y, z), pair['left'][name]) > 1e-12:
                raise ValueError('Arm laterality or symmetry')
        for side, limb in pair.items():
            p = parameters(side)
            for start, end, offset in [('shoulder', 'elbow', 'elbow'), ('elbow', 'hand_centre', 'hand')]:
                if abs(math.dist(limb[start], limb[end])-math.hypot(*p[offset])) > 1e-12:
                    raise ValueError('Changed arm length')
    if result['closer']['right']['elbow'][0] >= result['wider']['right']['elbow'][0]:
        raise ValueError('Posture order')
    return result


def lines(frame):
    q = frame['upper_q']
    origin = frame['upper']
    if (abs(math.hypot(*q)-1) > 1e-9
            or math.dist(V.add(origin, V.rotate(q, JOINT)), frame['joint']) > TOL):
        raise ValueError('Frame registration mismatch')
    def local(name):
        return V.rotate(V.quat_conjugate(q), V.sub(frame[name], origin))
    pair = {side: [local(side+'_eye'), local(side+'_anchor')] for side in SIDES}
    if not all(a[0] < 0 < b[0] for a, b in zip(pair['left'], pair['right'], strict=True)):
        raise ValueError('Reversed line endpoints')
    return pair


def distance(line, shape):
    axis = shape['axis']
    near = nearest(line, axis)
    d = near['distance_m']
    # Independent lower bound from separation along the candidate normal.
    # A matching feasible upper bound certifies the finite-segment minimum.
    if d > 1e-12:
        n = V.scale(V.sub(near['line_xyz'], near['route_xyz']), 1/d)
        lower = min(V.dot(p, n) for p in line)-max(V.dot(p, n) for p in axis)
        if abs(lower-d) > 1e-9:
            raise ValueError('Distance certificate failed')
    return d-shape['radius_m'], near['line_t'], near['route_t']


def classify(gap):
    if not math.isfinite(gap):
        raise ValueError('Nonfinite distance')
    return 'inside' if gap < -TOL else 'outside' if gap > TOL else 'unresolved'


def compare(run, drawings):
    changes, results = Counter(), {}
    for pose in POSES:
        results[pose] = dict(counts=Counter(), by_side={s: Counter() for s in SIDES},
                             minimum=None, maximum_gap_m=-math.inf, by_part={})
    for index, frame in enumerate(run['frames']):
        for line_side, segment in lines(frame).items():
            states = []
            for pose, drawing in drawings.items():
                row = results[pose]
                closest = math.inf
                for arm_side, limb in drawing.items():
                    for name, shape in limb['parts'].items():
                        gap, t, u = distance(segment, shape)
                        closest = min(closest, gap)
                        part = row['by_part'].setdefault(name, dict(counts=Counter(), minimum_gap_m=math.inf))
                        part['minimum_gap_m'] = min(part['minimum_gap_m'], gap)
                        part['counts'][classify(gap)] += 1
                        if row['minimum'] is None or gap < row['minimum']['gap_m']:
                            row['minimum'] = dict(gap_m=gap, frame=index, t_s=frame['t'], part=name,
                                                  line=line_side, arm=arm_side, line_t=t, axis_t=u)
                row['maximum_gap_m'] = max(row['maximum_gap_m'], closest)
                state = classify(closest)
                row['counts'][state] += 1
                row['by_side'][line_side][state] += 1
                states.append(state)
            changes['_to_'.join(states)] += 1
    return dict(kg=run['person_kg'], frames=len(run['frames']), paired=changes, poses=results)


def hashes():
    files = [PLAN, Path(__file__).resolve(), ROOT/'scripts/contact_clearance.py',
             ROOT/'simulation/src/odm_sim/stage08a_multibody_3d.py', ROOT/SOURCE['replay'],
             ROOT/'work/span-motion-v1/summary.json']
    return {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in files}


def report():
    before = hashes()
    movie = json.loads((ROOT/SOURCE['replay']).read_bytes())
    if not (before[SOURCE['replay']] == SOURCE['replay_sha256']
            and before['work/span-motion-v1/summary.json'] == movie['source_sha256'] == SOURCE['summary_sha256']
            and movie['quaternions'] == 'Hamilton [w,x,y,z], body-local to world'
            and movie['axes'] == 'World metres. X lateral, Y up, +Z towards wall. Wall reaction along -Z.'
            and [r['person_kg'] for r in movie['runs']] == list(range(60,121,10))
            and sum(len(r['frames']) for r in movie['runs']) == 3697):
        raise ValueError('Replay or summary changed')
    drawings = poses()
    runs = [compare(run, drawings) for run in movie['runs']]
    f = movie['runs'][3]['frames'][0]
    plot = dict(kg=90, t_s=f['t'], origin_world_m=f['upper'], upper_q=f['upper_q'],
                joint_m=JOINT, lines=lines(f), poses=drawings)
    if before != hashes() or f['t'] != 0:
        raise ValueError('Changed source or unexpected initial frame')
    return dict(scope=json.loads(PLAN.read_bytes())['scope'], hashes=before, tolerance_m=TOL,
                paired=sum((r['paired'] for r in runs), Counter()), runs=runs, plot=plot)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-source', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.verify_source:
        verify_source()
        print('Verified reference parameters and digests')
    if args.output:
        if args.output.exists():
            parser.error('Fresh output file required')
        result = report()
        with args.output.open('x', encoding='utf-8', newline='\n') as fp:
            json.dump(result, fp, indent=2, allow_nan=False)
            fp.write('\n')
        print(result['paired'])
    elif not args.verify_source:
        parser.error('Specify --output, --verify-source or both')
