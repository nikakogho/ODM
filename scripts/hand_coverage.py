"""Local-only marker diagnostics on the original pose and replay selections."""
from hashlib import sha256
import json

import numpy as np

from scripts import rig_poses as rig, rig_replay as replay

ROOT = rig.source.ROOT
HANDS = [side + suffix for side in 'LR' for suffix in ('WRA', 'WRB', 'FIN')]
LABELS = list(dict.fromkeys(rig.LABELS + HANDS))


def local_clip(name):
    import ezc3d
    path = ROOT / 'tmp/pose-study' / (name + '.c3d')
    if sha256(path.read_bytes()).hexdigest() != rig.source.PLAN['files'][name]:
        raise ValueError('Unexpected recording hash')
    source = ezc3d.c3d(str(path))
    params = source['parameters']['POINT']
    names = params['LABELS']['value']
    descriptions = params['DESCRIPTIONS']['value']
    if (params['UNITS']['value'] != ['mm'] or source['header']['points']['frame_rate'] != 120
            or any(names.count(k) != 1 for k in LABELS)):
        raise ValueError('Unexpected marker labels, units or rate')
    xyz = source['data']['points'][:3]
    raw = {k: xyz[:, names.index(k)].T for k in LABELS}
    residuals = source['data']['meta_points']['residuals'][0]
    metadata = {k: dict(description=descriptions[names.index(k)],
                        finite=int(np.isfinite(raw[k]).all(axis=1).sum()),
                        negativeResiduals=int((residuals[names.index(k)] < 0).sum()))
                for k in HANDS}
    extra = {k: descriptions[i] for i, k in enumerate(names) if k.split('-')[0] in HANDS
             and k not in HANDS}
    return raw, dict(markers=metadata, ignoredSuffixes=extra)


def left_bent(features, categories, clips, library):
    # The two turn tails are carved out of category 0 only. Left-bent stays in 1.
    subset = categories == 1
    names = rig.GROUPS[1]
    labels = rig.clusters(features[subset], len(names))
    i, = [i for i, entry in enumerate(names) if entry[0] == 'left-bent']
    subset[subset] = labels == i
    actual = rig.summarize(features[subset], clips[subset], *names[i])
    if actual != next(p for p in library['poses'] if p['id'] == 'left-bent'):
        raise ValueError('Left-bent cluster did not reproduce')
    return subset


def norm(v):
    return np.linalg.norm(v, axis=1)


def angle(a, b):
    return np.degrees(np.arccos(np.clip(rig.dot(rig.unit(a), rig.unit(b)), -1, 1)))


def stats(values):
    if not len(values):
        return None
    return dict(zip(('min', 'median', 'p95', 'max'),
                    np.percentile(values, [0, 50, 95, 100]).round(5).tolist(), strict=True))


def side_data(raw, side, complete):
    a, b, f, e = (raw[side + k] for k in ('WRA', 'WRB', 'FIN', 'ELB'))
    mid = (a + b) / 2
    bar, hand, forearm, alternative = a - b, f - mid, a - e, mid - e
    span = norm(bar)
    baseline = np.median(span[complete & np.isfinite(span)])
    if not baseline > 0:
        raise ValueError('Invalid wrist bar reference')
    flagged = np.abs(span / baseline - 1) > .20
    finite = np.isfinite(np.hstack((a, b, f, e))).all(axis=1)
    # Also require a non-collinear hand triangle for a transverse direction.
    height = norm(np.cross(bar, hand)) / np.maximum(span, 1e-6)
    usable = finite & (np.minimum.reduce([span, norm(hand), height, norm(forearm),
                                          norm(alternative)]) >= 1e-6)

    def describe(mask):
        keep = mask & usable
        # Never treat frames across a missing observation or a cluster gap as adjacent.
        adjacent = keep[:-1] & keep[1:]
        first = np.flatnonzero(adjacent)
        second = first + 1
        jump = angle(hand[first], hand[second])
        stable = ~(flagged[first] | flagged[second])
        return dict(finite=int((mask & finite).sum()), degenerate=int((mask & finite & ~usable).sum()),
                    spanFlags=int((mask & flagged).sum()), spanMm=stats(span[keep]),
                    handLengthMm=stats(norm(hand[keep])), triangleHeightMm=stats(height[keep]),
                    forearmDegrees=stats(angle(forearm[keep], hand[keep])),
                    midpointForearmDegrees=stats(angle(alternative[keep], hand[keep])),
                    consecutivePairs=len(first), handTurnDegrees=stats(jump),
                    unflaggedTurnDegrees=stats(jump[stable]),
                    markerStepMm={k: stats(norm(p[second] - p[first]))
                                  for k, p in zip(('WRA', 'WRB', 'FIN'), (a, b, f), strict=True)})

    return usable, flagged, describe


def summarize(raw, complete, scheduled, bent):
    sides = {s: side_data(raw, s, complete) for s in 'LR'}
    usable = sides['L'][0] & sides['R'][0]
    flagged = sides['L'][1] | sides['R'][1]
    result = {}
    for key, mask in [('complete', complete), ('scheduled', scheduled), ('leftBent', bent)]:
        row = result[key] = dict(n=int(mask.sum()), bothUsable=int((mask & usable).sum()),
                                 flaggedEither=int((mask & flagged).sum()),
                                 usableUnflagged=int((mask & usable & ~flagged).sum()))
        if mask.any():
            for side, (_, _, describe) in sides.items():
                row[side] = describe(mask)
    result['scheduledLeftBent'] = int((scheduled & bent).sum())
    return result


def report():
    library = json.loads(replay.POSES.read_bytes())
    if library['hashes'] != rig.source.PLAN['files']:
        raise ValueError('Changed library sources')
    clips, arrays, groups, ids, records = {}, [], [], [], {}
    for name in library['hashes']:
        raw, metadata = local_clip(name)
        complete = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
        scheduled = np.zeros_like(complete)
        scheduled[complete], timing = replay.scheduled(raw)
        points, checks = rig.project(raw)
        if library['counts'][name] != checks:
            raise ValueError('Original frame selection changed')
        data, group = rig.features(points)
        arrays.append(data)
        groups.append(group)
        ids.extend([name] * len(data))
        clips[name] = dict(total=len(complete), clock=timing, **metadata)
        records[name] = raw, complete, scheduled
    ids = np.array(ids)
    bent = left_bent(np.concatenate(arrays), np.concatenate(groups), ids, library)
    for name, (raw, complete, scheduled) in records.items():
        mask = np.zeros_like(complete)
        mask[complete] = bent[ids == name]
        clips[name].update(summarize(raw, complete, scheduled, mask))
    totals = {key: {field: sum(c[key][field] for c in clips.values())
                    for field in ('n', 'bothUsable', 'flaggedEither', 'usableUnflagged')}
              for key in ('complete', 'scheduled', 'leftBent')}
    return dict(hashes=library['hashes'], originalMarkers=rig.LABELS, fps=120,
                stride=replay.STRIDE, spanRelativeThreshold=.20, totals=totals, clips=clips)


if __name__ == '__main__':
    (ROOT / 'project/hand-coverage.json').write_text(
        json.dumps(report(), indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')
