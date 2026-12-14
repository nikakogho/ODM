"""Compare straight segment lengths around recorded turns. No drive, force or wearer simulation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import rig_replay as replay, span_replay as archive

ROOT = replay.ROOT
OUTPUT = 'project/turn-travel.json'
HALF = 60
VARIANTS = dict(reference={}, translate=dict(mode='translate'), rotate=dict(mode='rotate'),
                narrow=dict(span=.75), wide=dict(span=1.25), lower=dict(lower=True),
                yawLeft=dict(yaw=-15), yawRight=dict(yaw=15), light=dict(kg=60), heavy=dict(kg=120))


def sources():
    names = ('scripts/turn_travel.py', 'scripts/rig_replay.py', 'scripts/rig_poses.py',
             'scripts/body_lateral.py', 'scripts/span_replay.py', 'scripts/motion_replay.py',
             'project/rig-poses.json', 'work/body-lateral-v1/protocol.json', archive.SUMMARY)
    return {name: sha256((ROOT/name).read_bytes()).hexdigest() for name in names}


def starts():
    result = {}
    for r in archive.records():
        if r['kg'] not in (60, 90, 120):
            continue
        raw = json.loads((archive.TRACES/r['trace_file']).read_bytes())
        archive.verify_trace(raw, r)
        frame = raw['frames'][0]
        geom = raw['inputs']['geometry']
        lines = [frame['lines'][s] for s in ('left', 'right')]
        eyes, anchors = (1000*np.array([x[k] for x in lines]) for k in ('eye_m', 'anchor_m'))
        state = frame['body_state_26']
        for i, side in enumerate(('left', 'right')):
            expected = np.array(state[:3]) + archive.rotate(state[3:7], geom[side+'_eye_lower_local_m'])
            if np.linalg.norm(1000*expected-eyes[i]) > 1e-6:
                raise ValueError('Initial eyes changed')
        if not (eyes[0, 0] < 0 < eyes[1, 0] and anchors[0, 0] < 0 < anchors[1, 0]):
            raise ValueError('Ambiguous side')
        result[int(r['kg'])] = (eyes, anchors, 1000*np.array(state[:3]), 1000*geom['wall_plane_z_m'])
    return result


def motion(back_l, back_r, front_r, yaw=0):
    # Use the same right/up/forward order as rig_poses. Both bases have determinant -1.
    unit = replay.rig.unit
    x = unit(back_r-back_l)
    v = front_r-back_r
    y = unit(np.cross(x, v))
    z = np.cross(y, x)
    basis = np.stack((x, y, z), axis=2)
    centre = (back_l+back_r+v-x*np.sum(x*v, axis=1)[:, None])/2
    up = np.array([0., 0., 1.])
    across = unit((x[0]-up*x[0, 2])[None])[0]
    level = np.stack((across, up, np.cross(up, across)), axis=1)
    a = np.deg2rad(yaw)
    c, s = np.cos(a), np.sin(a)
    level = level @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    rotation = level.T @ basis @ basis[0].T @ level
    if not (np.allclose(np.linalg.det(rotation), 1) and np.allclose(rotation[0], np.eye(3))):
        raise ValueError('Invalid frame registration')
    return (centre-centre[0]) @ level, rotation


def decompose(lengths):
    travel = lengths[0] - lengths
    common = travel.mean(axis=1)
    gap = travel[:, 0] - travel[:, 1]
    return common, gap


def free_ratio(travel):
    """Best max per-side error for any nonnegative fixed ratio and free offset."""
    # The normal (-w,1-w) has unit L1 norm, so its dot product gives signed
    # L-infinity distance. Half the range centres the strip optimally.
    def error(w):
        return float(np.ptp((1-w)*travel[:, 1]-w*travel[:, 0]))/2
    lo, hi = 0., 1.
    # The range of affine samples is convex. Bound remaining variation using
    # half the span of the slopes, including boundary optima.
    for _ in range(72):
        a, b = (2*lo+hi)/3, (lo+2*hi)/3
        if error(a) <= error(b):
            hi = b
        else:
            lo = a
    if (hi-lo)*np.ptp(travel.sum(axis=1))/2 > 1e-7:
        raise ValueError('Unresolved ratio precision')
    return min(error(w) for w in (0., lo, hi, .5, 1.))


def trial(window, start, mode='both', yaw=0, lower=False, span=1):
    eyes, anchors, origin, wall = start
    centre = eyes.mean(axis=0)
    if not lower:
        origin = centre
    eyes = centre + span*(eyes-centre)
    shift, rotation = motion(*window, yaw=yaw)
    if mode == 'translate':
        rotation[:] = np.eye(3)
    if mode == 'rotate':
        shift[:] = 0
    points = origin + shift[:, None, :] + (eyes-origin) @ rotation.transpose(0, 2, 1)
    if not np.allclose(points[0], eyes, rtol=0, atol=1e-7):
        raise ValueError('Initial point mismatch')
    lengths = np.linalg.norm(points-anchors, axis=2)
    common, gap = decompose(lengths)
    # Reflect the entire virtual scene and relabel sides.
    flip = np.diag([-1, 1, 1])
    reflected_rotation = flip @ rotation @ flip
    other = (origin+shift)[:, None, :] @ flip + ((eyes[::-1]-origin) @ flip) @ reflected_rotation.transpose(0, 2, 1)
    reflected = np.linalg.norm(other - anchors[::-1] @ flip, axis=2)
    mirror, opposite = decompose(reflected)
    if not (np.allclose(common, mirror) and np.allclose(gap, -opposite)):
        raise ValueError('Mirror mismatch')
    return dict(peak=float(abs(gap).max()/2), bestBias=float(np.ptp(gap)/4),
                freeRatio=free_ratio(lengths[0]-lengths), common=float(abs(common).max()), wall=bool((points[:, :, 2] >= wall).any()))


def windows():
    _, schedule = replay.sample()
    groups = []
    for name in replay.rig.source.PLAN['files']:
        labels = replay.rig.LABELS
        raw = replay.rig.source.load(name, labels)
        valid = {k: np.isfinite(v).all(axis=1) for k, v in raw.items()}
        all_ok = np.logical_and.reduce(list(valid.values()))
        waist = ('LBWT', 'RBWT', 'RFWT')
        ok = np.logical_and.reduce([valid[k] for k in waist])
        frames = np.flatnonzero(all_ok & (np.arange(len(ok)) % replay.STRIDE == 0))
        points, _ = replay.rig.project(raw)
        features, _ = replay.rig.features(points)
        poses = features[replay.scheduled(raw)[0]]
        selected = [r for r in schedule if r[0] == name]
        for direction in ('left-turn', 'right-turn'):
            accepted, omitted = [], 0
            for i, v, (_, key, q) in zip(frames, poses, selected, strict=True):
                if key != direction:
                    continue
                if replay.pose(v) != q:
                    raise ValueError('Turn schedule changed')
                start, stop = i-HALF, i+HALF+1
                if start < 0 or stop > len(ok) or not ok[start:stop].all():
                    omitted += 1
                    continue
                if not raw['LSHO'][i, 2] > raw['LBWT'][i, 2] > raw['LANK'][i, 2]:
                    raise ValueError('Review lab vertical')
                accepted.append((int(i), tuple(raw[k][start:stop] for k in waist)))
            groups.append((name, direction, omitted, accepted))
    return groups


def summary(values):
    def stats(key):
        return dict(zip(('min', 'median', 'max'), np.percentile([r[key] for r in values],
                                                               [0, 50, 100]).round(4).tolist()))
    return dict(n=len(values), wall=sum(r['wall'] for r in values),
                errorMm=stats('peak'), bestBiasMm=stats('bestBias'),
                freeRatioMm=stats('freeRatio'), commonMm=stats('common'))


def report():
    hashes = sources()
    refs = starts()
    groups = windows()
    cases = {}
    all_cases = []
    for label, spec in VARIANTS.items():
        by_group, pooled = [], []
        params = dict(spec)
        start = refs[params.pop('kg', 90)]
        for name, direction, omitted, group in groups:
            rows = [trial(window, start, **params) for _, window in group]
            by_group.append(dict(clip=name, group=direction, omitted=omitted, **summary(rows)))
            pooled.extend(rows)
        all_cases.append(pooled)
        cases[label] = dict(groups=by_group, **summary(pooled))
    matched, clock = [], []
    breakdown = []
    index = 0
    for clip, direction, _, group in groups:
        subset = []
        for centre, window in group:
            runs = [rows[index] for rows in all_cases]
            if not any(r['wall'] for r in runs):
                clock.append((clip, centre, window, runs[0]))
                matched.append(runs)
                subset.append(runs[0])
            index += 1
        breakdown.append(dict(clip=clip, group=direction, n=len(subset)))
    if not matched:
        raise ValueError('No common windows')
    controls = {key: summary(list(rows)) for key, rows in zip(VARIANTS, zip(*matched), strict=True)}
    # Inspect repeated observations and sensitivity to marker jitter. Hold the
    # original matched sample fixed. Count only the first nonoverlapping window
    # in clock order, then repeat after its end, separately for each recording.
    distinct, disjoint, smoothed = set(), [], []
    last = {}
    for clip, centre, window, ref in sorted(clock, key=lambda row: row[:2]):
        distinct.update((clip, i) for i in range(centre-HALF, centre+HALF+1))
        if centre-HALF > last.get(clip, -1):
            disjoint.append(ref)
            last[clip] = centre+HALF
        filtered = [np.stack([p[max(0, i-3):i+4].mean(axis=0) for i in range(len(p))]) for p in window]
        smoothed.append(trial(filtered, refs[90]))
    audit = dict(distinctFrames=len(distinct), stretches=sum((c, i-1) not in distinct for c, i in distinct),
                 disjoint=summary(disjoint), smoothed=summary(smoothed))
    if hashes != sources():
        raise ValueError('Source files changed')
    return dict(sources=hashes, audit=audit, records=replay.rig.source.PLAN['files'], halfFrames=HALF,
                fps=120, matchedGroups=breakdown, variants=VARIANTS, cases=cases, matched=controls, sharedDriveTested=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, allow_nan=False, indent=2)
        stream.write('\n')
