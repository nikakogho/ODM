"""Virtual line paths vs recorded limb marker segments. No force or contact prediction."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import central_pull as pull
from scripts.roll_timing import DIGEST

turns = pull.turns
ROOT = turns.ROOT
OUTPUT = 'project/line-clearance.json'
WAIST = ['LBWT', 'RBWT', 'RFWT']
LIMBS = [s+k for s in 'LR' for k in ('SHO', 'ELB', 'WRA', 'WRB', 'FIN')]
N = 2*turns.HALF+1
PROBES = [25, 50, 75, 100]
HEIGHTS = [0, 100, 200, 300]
SETTINGS = dict(reference={}, left=dict(yaw=-15), right=dict(yaw=15),
                up=dict(vertical=50), down=dict(vertical=-50),
                forward=dict(depth=50), back=dict(depth=-50))


def sources():
    files = ['scripts/line_clearance.py', 'scripts/central_pull.py', turns.OUTPUT,
             'project/roll-response.json', 'project/raised-response.json']
    return {**turns.sources(), **{f: sha256((ROOT/f).read_bytes()).hexdigest() for f in files}}


def distance(a, b, c, d):
    """Shortest gap between closed segments AB and CD, including point degeneracies."""
    dot = pull.dot
    u, v, w = b-a, d-c, a-c
    uu, vv, uv, uw, vw = dot(u, u), dot(v, v), dot(u, v), dot(u, w), dot(v, w)

    def clamp(x, y):
        return np.clip(x/np.where(y > 0, y, 1.), 0., 1.)

    def gap(s, t):
        return pull.norm(w+np.asarray(s)[..., None]*u-np.asarray(t)[..., None]*v)

    normal = np.cross(u, v)
    det = dot(normal, normal)
    denom = np.where(det > 0, det, 1.)
    s = dot(np.cross(v, w), normal)/denom
    t = dot(np.cross(u, w), normal)/denom
    inside = (det > 0) & (s >= 0) & (s <= 1) & (t >= 0) & (t <= 1)
    return np.minimum.reduce([gap(0, clamp(vw, vv)), gap(1, clamp(vw+uv, vv)),
                              gap(clamp(-uw, uu), 0), gap(clamp(uv-uw, uu), 1),
                              np.where(inside, gap(s, t), np.inf)])


def starts(kg, original, raised):
    def read(folder, name, inputs, frames):
        raw = json.loads((folder/f'{kg}-0-250.json').read_bytes())['raw']
        rows = json.loads((ROOT/'project'/(name+'-response.json')).read_bytes())['rows']
        row, = [r for r in rows if r['kg'] == kg and r['sign'] == 0 and r['dt'] == .00025
                and r.get('mode', 'shared') == 'shared']
        if DIGEST(raw['frames']) != row[frames] or DIGEST(raw['inputs']) != row[inputs]:
            raise ValueError('Unexpected reference trace')
        lines = [raw['frames'][0]['lines'][k] for k in ('left', 'right')]
        eyes, anchors = (1000*np.array([x[k] for x in lines]) for k in ('eye_m', 'anchor_m'))
        return eyes, anchors, 1000*raw['inputs']['geometry']['wall_plane_z_m']

    base, anchors, wall = read(original, 'roll', 'input_hash', 'frames_hash')
    higher, check, plane = read(raised/'shared', 'raised', 'inputHash', 'framesHash')
    if not np.allclose(anchors, check, rtol=0, atol=1e-6) or wall != plane:
        raise ValueError('Anchor or plane changed')
    ray = (anchors-base)/(anchors-base)[:, 1:2]
    if pull.norm(higher-base-100*ray).max() > .1:
        raise ValueError('Review settled start')
    return np.stack([base, higher, base+200*ray, base+300*ray]), anchors, wall


def recordings():
    source = turns.replay.rig.source
    recordings = {}
    counts = {}
    for clip in source.PLAN['files']:
        raw = source.load(clip, WAIST+LIMBS)
        waist = np.stack([raw[k] for k in WAIST], 1)
        arms, flags = [], []
        for side in 'LR':
            sho, elbow, a, b, finger = [raw[side+k] for k in ('SHO', 'ELB', 'WRA', 'WRB', 'FIN')]
            span = pull.norm(a-b)
            flags.append(abs(span/np.nanmedian(span)-1) > .20)
            arms.append(np.stack([sho, elbow, (a+b)/2, finger], 1))
        recordings[clip] = waist, np.stack(arms, 1), np.logical_or(*flags)
        counts[clip] = dict(frames=len(waist), tail=len(waist) % N,
                            missing={k: int((~np.isfinite(v).all(1)).sum()) for k, v in raw.items()})
    return recordings, counts


def matched():
    prior = json.loads((ROOT/turns.OUTPUT).read_bytes())
    if prior['sources'] != turns.sources() or prior['variants'] != turns.VARIANTS:
        raise ValueError('Changed turn inputs')
    refs, used, counts = turns.starts(), [], []
    for clip, group, _, windows in turns.windows():
        keep = [(clip, i-turns.HALF) for i, w in windows if not any(
                pull.registered(w, refs, spec)[2] for spec in turns.VARIANTS.values())]
        used.extend(keep)
        counts.append(dict(clip=clip, group=group, n=len(keep)))
    if counts != prior['matchedGroups']:
        raise ValueError('Changed turn set')
    return used


def transform(waist, arms, yaw):
    left, right, front = waist.transpose(1, 0, 2)
    shift, rotation = turns.motion(left, right, front, yaw)
    x = turns.replay.rig.unit(right-left)[0]
    v = front[0]-right[0]
    centre = (left[0]+right[0]+v-x*np.dot(x, v))/2
    up = np.array([0., 0., 1.])
    across = turns.replay.rig.unit((x-up*x[2])[None])[0]
    a = np.deg2rad(yaw)
    c, s = np.cos(a), np.sin(a)
    level = np.stack([across, up, np.cross(up, across)], 1) @ np.array([[c,0,-s],[0,1,0],[s,0,c]])
    return shift, rotation, (arms-centre) @ level


def prepare(recordings, windows, yaw):
    kept, labels, flags = [], [], []
    for clip, start in windows:
        waist, arms, flagged = [x[start:start+N] for x in recordings[clip]]
        if len(waist) != N or not np.isfinite(waist).all():
            continue
        kept.append(transform(waist, arms, yaw))
        labels.append(clip)
        flags.append(flagged)
    return (*[np.concatenate(x) for x in zip(*kept)], np.array(labels), np.concatenate(flags))


def compare(data, geometry, vertical=0, depth=0):
    shift, rotation, arms, labels, flagged = data
    eyes, anchors, wall = geometry
    origin = eyes[0].mean(0)+[0, vertical, depth]
    points = (origin+shift)[:, None, None]+np.einsum('fij,hkj->fhki', rotation, eyes-origin)
    if not np.allclose(points[::N], eyes, rtol=0, atol=1e-7):
        raise ValueError('Changed start')
    limbs = arms+origin
    available = np.isfinite(limbs).all((1, 2, 3))
    eye_wall = (points[..., 2] >= wall).any((1, 2))
    arm_wall = (limbs[..., 2] >= wall).any((1, 2))
    valid = available & ~flagged & ~eye_wall & ~arm_wall
    a = limbs[:, :, :-1].reshape(len(arms), 1, 1, 6, 3)
    b = limbs[:, :, 1:].reshape(a.shape)
    gaps = distance(points[..., None, :], anchors[:, None, :], a, b)
    # A straight virtual support to the original waist point, not a proposed harness.
    links = distance(points[:, :1, :, None, :], points[..., None, :], a, b)
    combined = np.minimum(gaps, links)
    if not np.allclose(gaps[:, 0], combined[:, 0], equal_nan=True):
        raise ValueError('Zero-height link changed the path')
    above = (limbs[:, :, 2, 1] > limbs[:, :, 0, 1]).any(1)
    return gaps, combined, valid, dict(wristAboveShoulder=int(above.sum()),
                             retainedAbove=int((above & valid).sum()), missing=int((~available).sum()), wrist=int(flagged.sum()),
                             pointWall=int(eye_wall.sum()), armWall=int(arm_wall.sum()))


def summarize(gaps, valid, labels):
    if not np.isfinite(gaps[valid]).all():
        raise ValueError('Invalid retained distance')
    values = np.where(valid[:, None, None, None], gaps, np.inf)
    stats = []
    for h, row in zip(HEIGHTS, values.transpose(1, 0, 2, 3), strict=True):
        best = row.min((1, 2))
        within = best[:, None] <= PROBES
        counts = within.reshape(len(labels), N, -1).any(1)
        near = row <= 50
        stats.append(dict(height=h, minMm=round(float(best.min()), 2) if valid.any() else None,
                          frames=within.sum(0).tolist(), windows=counts.sum(0).tolist(),
                          clips={k: counts[labels == k].sum(0).tolist() for k in sorted(set(labels.tolist()))},
                          lines50=near.any(2).sum(0).tolist(),
                          limbs50=near.reshape(-1, 2, 2, 3).any((1, 2)).sum(0).tolist(),
                          cross50=int((near[:, 0, 3:].any(1) | near[:, 1, :3].any(1)).sum())))
    return dict(frames=int(valid.sum()), windows=int(valid.reshape(-1, N).any(1).sum()),
                complete=int(valid.reshape(-1, N).all(1).sum()), rows=stats)


def report(original, raised):
    clips, inputs = recordings()
    disjoint = [(k, i) for k, (waist, _, _) in clips.items() for i in range(0, len(waist)-N+1, N)]
    results = {}
    cases = {kg: starts(kg, original, raised) for kg in (60, 120)}
    for name, windows in [('disjoint', disjoint), ('turns', matched())]:
        cache = {y: prepare(clips, windows, y) for y in (0, -15, 15)}
        labels = cache[0][3]
        group = dict(scheduled=len(windows), waist=len(labels), cases={})
        for kg, geometry in cases.items():
            variants = {key: compare(cache[opts.get('yaw', 0)], geometry,
                                     opts.get('vertical', 0), opts.get('depth', 0))
                        for key, opts in SETTINGS.items()}
            common = np.logical_and.reduce([v[2] for v in variants.values()])
            gaps, combined, valid, reasons = variants['reference']
            complete = np.repeat(valid.reshape(-1, N).all(1), N)
            group['cases'][str(kg)] = dict(
                excluded=reasons, reference=summarize(gaps, valid, labels),
                linked=summarize(combined, valid, labels),
                complete=summarize(gaps, complete, labels),
                common={k: dict(frames=int(common.sum()), windows=int(common.reshape(-1, N).any(1).sum()),
                                line=[r['windows'] for r in summarize(v[0], common, labels)['rows']],
                                linked=[r['windows'] for r in summarize(v[1], common, labels)['rows']])
                        for k, v in variants.items()})
        results[name] = group
    return dict(sources=sources(), inputs=inputs, windowFrames=N, probes=PROBES, settings=SETTINGS, **results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--raised', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report(args.original, args.raised)
    with args.output.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
