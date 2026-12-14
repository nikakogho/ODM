"""Compare ideal point forces on a virtual rigid body. No contact or drive dynamics."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import turn_travel as turns

ROOT = turns.ROOT
OUTPUT = 'project/central-pull.json'
KEYS = ('directionPct', 'midpointNmPerKn', 'irreducibleNmPerKn',
        'sharedForcePct', 'sharedMomentNmPerKn', 'imbalancePct')
SHARES = dict(equal=.5, left=.6, right=.4, parallel=None)


def sources():
    files = [turns.OUTPUT, 'project/shared-travel.json', 'scripts/central_pull.py']
    return {**turns.sources(), **{f: sha256((ROOT/f).read_bytes()).hexdigest() for f in files}}


def norm(values):
    return np.linalg.norm(values, axis=-1)


def dot(a, b):
    return np.sum(a*b, axis=-1)


def compare(eyes, anchors, tensions):
    """Per frame, coordinates in mm. Norm(moment)/norm(force) is numerically Nm per kN."""
    directions = anchors-eyes
    lengths = norm(directions)
    axis = directions.mean(axis=1)
    if (np.any(lengths <= 0) or np.any(norm(axis) <= 0) or np.any(tensions < 0)
            or not all(np.isfinite(x).all() for x in (eyes, anchors, tensions))):
        raise ValueError('Invalid force geometry')
    unit = directions/lengths[:, :, None]
    forces = tensions[:, :, None]*unit
    force = forces.sum(axis=1)
    arm = eyes-eyes.mean(axis=1, keepdims=True)
    moment = np.cross(arm, forces).sum(axis=1)
    total = norm(force)
    if np.any(total <= 1e-12):
        raise ValueError('Undefined resultant')
    central = axis/norm(axis)[:, None]
    projected = central*np.maximum(0, dot(force, central))[:, None]
    signed = dot(moment, force)/total**2
    # Check the scalar triple product independently, then reconstruct the
    # moment left after allowing the single force an arbitrary application point.
    triple = dot(eyes[:, 0]-eyes[:, 1], np.cross(unit[:, 0], unit[:, 1]))
    expected = np.prod(tensions, axis=1)*triple/total**2
    offset = np.cross(force, moment)/total[:, None]**2
    missed = moment-np.cross(offset, force)
    if not (np.allclose(signed, expected, atol=1e-9, rtol=1e-10) and
            np.allclose(missed, signed[:, None]*force, atol=1e-8, rtol=1e-9)):
        raise ValueError('Moment projection mismatch')
    # Second comparator keeps both original force directions and the sum
    # of tension magnitudes, but divides the sum equally at every instant.
    shared = unit*tensions.mean(axis=1)[:, None, None]
    shared_force = shared.sum(axis=1)
    shared_moment = np.cross(arm, shared).sum(axis=1)
    return dict(directionPct=100*norm(force-projected)/total, midpointNmPerKn=norm(moment)/total,
                irreducibleNmPerKn=abs(signed), sharedForcePct=100*norm(force-shared_force)/total,
                sharedMomentNmPerKn=norm(moment-shared_moment)/total,
                imbalancePct=100*abs(tensions[:, 0]-tensions[:, 1])/tensions.sum(axis=1))


def maxima(values):
    return {key: round(float(np.max(v)), 9) for key, v in values.items()}


def straight():
    archive = turns.archive
    index = archive.motion.verified(archive.SUMMARY, archive.SUMMARY_SHA)
    prior = json.loads((ROOT/'project/shared-travel.json').read_bytes())
    rows = []
    for r, old in zip(index['rows'], prior['rows'], strict=True):
        raw = json.loads((archive.TRACES/r['trace_file']).read_bytes())
        archive.verify_trace(raw, r)
        frames = raw['frames']
        samples = archive.paired_samples(raw['samples'])[1:]
        duplicate = len(frames) == len(samples)+1 and frames[-1] == frames[-2]
        if duplicate:
            frames = frames[:-1]
        for f, sample in zip(frames, samples, strict=True):
            if (f['elapsed_s'] != sample['elapsed_i2_2c_s'] or
                    any(f['lines'][s]['tension_n'] != sample[s+'_tension_n'] for s in ('left','right'))):
                raise ValueError('Frame and sensor disagree')
        lines = [[f['lines'][s] for s in ('left', 'right')] for f in frames]
        def get(field):
            return np.array([[x[field] for x in pair] for pair in lines])
        if (r['trajectory_hash'] != old['trace'] or len(lines) != old['samples']
                or round(raw['inputs']['equipment']['mass_kg'], 3) != prior['gearKg']):
            raise ValueError('Different straight comparison')
        result = compare(1000*get('eye_m'), 1000*get('anchor_m'), get('tension_n'))
        rows.append(dict(kg=r['kg'], dt=r['dt_s'], n=len(lines), duplicate=duplicate, **maxima(result)))
    return dict(rows=rows, n=sum(r['n'] for r in rows), gearKg=prior['gearKg'],
                peaks={k: max(r[k] for r in rows) for k in KEYS})


def registered(window, refs, spec):
    eyes, anchors, lower, wall = refs[spec.get('kg', 90)]
    centre = eyes.mean(axis=0)
    pivot = lower if spec.get('lower') else centre
    shift, rotations = turns.motion(*window, yaw=spec.get('yaw', 0))
    if spec.get('mode') == 'translate':
        rotations[:] = np.eye(3)
    if spec.get('mode') == 'rotate':
        shift[:] = 0
    arms = centre + spec.get('span', 1)*(eyes-centre) - pivot
    points = pivot + shift[:, None] + np.einsum('fij,kj->fki', rotations, arms)
    gap = turns.decompose(norm(anchors-points))[1]
    return points, anchors, bool(np.any(points[:, :, 2] >= wall)), float(np.max(abs(gap))/2)


def sweep(points, anchors):
    lengths = norm(anchors-points)
    scenarios = {}
    for key, share in SHARES.items():
        loads = lengths if share is None else np.tile([share, 1-share], (len(points), 1))
        metrics = compare(points, anchors, loads)
        scenarios[key] = maxima(metrics)
    if (scenarios['parallel']['directionPct'] > 1e-7 or
            abs(scenarios['right']['irreducibleNmPerKn'] - scenarios['left']['irreducibleNmPerKn']) > 1e-7):
        raise ValueError('Split symmetry or parallel control failed')
    return scenarios


def summarize(runs):
    def stats(name, key):
        values = [r[name][key] for r in runs]
        return dict(zip(('min', 'median', 'max'), np.percentile(values, [0, 50, 100]).round(7).tolist()))
    return dict(n=len(runs), **{name: {k: stats(name, k) for k in KEYS} for name in SHARES})


def report():
    hashes = sources()
    prior = json.loads((ROOT/turns.OUTPUT).read_bytes())
    if prior['sources'] != turns.sources() or prior['variants'] != turns.VARIANTS:
        raise ValueError('Turn inputs changed')
    refs = turns.starts()
    kept, counts = [], []
    for clip, label, _, windows in turns.windows():
        count = 0
        for centre, window in windows:
            poses = {k: registered(window, refs, spec) for k, spec in turns.VARIANTS.items()}
            if any(p[2] for p in poses.values()):
                continue
            count += 1
            kept.append((clip, centre, poses, window))
        counts.append(dict(clip=clip, group=label, n=count))
    if counts != prior['matchedGroups']:
        raise ValueError('Turn selection changed')
    results = {}
    for k in turns.VARIANTS:
        rows = [poses[k] for _, _, poses, _ in kept]
        error = np.percentile([p[3] for p in rows], [0, 50, 100]).round(4).tolist()
        if error != [prior['matched'][k]['errorMm'][stat] for stat in ('min', 'median', 'max')]:
            raise ValueError('Registration changed')
        results[k] = summarize([sweep(p, a) for p, a, _, _ in rows])
    disjoint, smoothed, last = [], [], {}
    for clip, centre, poses, window in sorted(kept, key=lambda row: row[:2]):
        if centre-turns.HALF > last.get(clip, -1):
            disjoint.append(sweep(*poses['reference'][:2]))
            last[clip] = centre+turns.HALF
        filtered = [np.stack([p[max(0, i-3):i+4].mean(axis=0) for i in range(len(p))]) for p in window]
        points, anchors, wall, _ = registered(filtered, refs, {})
        if wall:
            raise ValueError('Smoothed sample outside matched set')
        smoothed.append(sweep(points, anchors))
    archived = straight()
    if hashes != sources():
        raise ValueError('Source changed during run')
    return dict(sources=hashes, straight=archived, turns=results, disjoint=summarize(disjoint),
                smoothed=summarize(smoothed), shares=SHARES, dynamicsTested=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, allow_nan=False, indent=2)
        stream.write('\n')
