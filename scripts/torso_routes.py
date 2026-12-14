"""Compare chest and waist routes on synthetic drawings and matched movement frames."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import line_clearance as study

ROOT = study.ROOT
OUTPUT = 'project/torso-routes.json'
JS = 'scripts/torso_routes.js'
PROBES = [25, 50, 75]
UNIT = study.turns.replay.rig.unit


def sources():
    names = ['scripts/torso_routes.py', JS, study.OUTPUT, 'desk/rig-model.js', 'desk/rig-bands.js',
             'desk/rig-panels.js', 'scripts/rig_audit.js', 'project/rig-profiles.json']
    return {**study.sources(), **{k: sha256((ROOT/k).read_bytes()).hexdigest() for k in names}}


def js(**payload):
    text = json.dumps(payload, allow_nan=False, separators=(',', ':'))
    return json.loads(subprocess.check_output(['node', JS], input=text, cwd=ROOT, text=True))


def static(cases, resolution):
    controls = {}
    for kg, (eyes, anchors, wall) in cases.items():
        centre = eyes[0].mean(0)
        controls[kg] = dict(low=(eyes[0]-centre).tolist(), high=(eyes[-1]-centre).tolist(),
                            anchors=(anchors-centre).tolist(), wall=wall-centre[2])
    rows = js(cases=controls, resolution=resolution)
    out = {}
    for kg in cases:
        scenes = [r for r in rows if r['kg'] == kg]
        if len(scenes) != 221 or len({(s['profile'], s['pose']) for s in scenes}) != 221:
            raise ValueError('Incomplete drawing grid')
        results = {}
        for key in scenes[0]['hits']:
            flagged = [s for s in scenes if s['hits'][key]]
            results[key] = dict(any=len(flagged),
                standing=sum(s['pose'] == 'stand' for s in flagged),
                profiles=len({s['profile'] for s in flagged}),
                poses=len({s['pose'] for s in flagged}),
                byPose={p: sum(s['pose'] == p for s in flagged) for p in sorted({s['pose'] for s in flagged})},
                insideWall=sum(not s['pastWall'] for s in flagged),
                parts={p: sum(p in s['hits'][key] for s in flagged) for p in ('arms','trunk','head','lower')})
        out[kg] = dict(scenes=len(scenes), insideWall=sum(not s['pastWall'] for s in scenes), routes=results)
    return out, rows


def basis(arms):
    # Coordinates are already in virtual right/up/forward order.
    up = UNIT(arms[:, :, 0].mean(1))
    right = UNIT(arms[:, 1, 0]-arms[:, 0, 0])
    forward = UNIT(np.cross(right, up))
    result = np.stack((np.cross(up, forward), up, forward), 2)
    if not np.allclose(np.linalg.det(result), 1):
        raise ValueError('Invalid torso frame')
    return result


def elbow_mask(recordings, schedule):
    # Both-wrists-raised group is independent of the turn split.
    rig = study.turns.replay.rig
    clips, vectors, indices = [], [], []
    raw_mask = {}
    for name, (waist, _, _) in recordings.items():
        raw = rig.source.load(name, rig.LABELS)
        ok = np.logical_and.reduce([np.isfinite(v).all(1) for v in raw.values()])
        features, categories = rig.features(rig.project(raw)[0])
        both = categories == 3
        vectors.extend(features[both])
        clips.extend([name]*int(both.sum()))
        indices.extend(np.flatnonzero(ok)[both])
        raw_mask[name] = np.zeros(len(waist), dtype=bool)
    clips, vectors = np.array(clips), np.array(vectors)
    group = rig.GROUPS[3]
    target = group.index(('elbows-high', 'Elbows high'))
    selected = rig.clusters(vectors, len(group)) == target
    pose = rig.summarize(vectors[selected], clips[selected], *group[target])
    prior = json.loads(study.turns.replay.POSES.read_bytes())
    if pose not in prior['poses']:
        raise ValueError('Changed elbows-high frames')
    for name, i in zip(clips[selected], np.array(indices)[selected], strict=True):
        raw_mask[name][i] = True
    return np.concatenate([raw_mask[k][i:i+study.N] for k, i in schedule
                           if np.isfinite(recordings[k][0][i:i+study.N]).all()])


def movement(data, geometry, previous, elbows):
    shift, rotation, arms, labels, _ = data
    gaps, linked, valid, _ = study.compare(data, geometry)
    for dist, ref in [(gaps, 'reference'), (linked, 'linked')]:
        if study.summarize(dist, valid, labels) != previous[ref]:
            raise ValueError('Changed marker comparison')
    eyes, anchors, wall = geometry
    origin = eyes[0].mean(0)
    points = (eyes[[0,-1]]-origin) @ rotation[valid, None].transpose(0, 1, 3, 2)
    arms = arms[valid]-shift[valid, None, None]
    frame = basis(arms)
    def local(v):
        return v @ frame
    low, high = [local(p) for p in points.transpose(1, 0, 2, 3)]
    ends = local(anchors-origin-shift[valid, None])
    torso = js(frames=[dict(low=a.tolist(), high=b.tolist(), anchors=c.tolist(), normal=z.tolist(), wall=w)
                       for a, b, c, z, w in zip(low, high, ends, frame[:, 2], wall-origin[2]-shift[valid, 2], strict=True)])
    local_arms = arms @ frame[:, None]
    first = local_arms[:, :, :-1].reshape(-1, 1, 6, 3)
    last = local_arms[:, :, 1:].reshape(-1, 1, 6, 3)

    def gap(a, b):
        return study.distance(a[..., None, :], b[..., None, :], first, last).min((1, 2))

    free = gap(high, ends)
    routes = {'waist': np.minimum(free, gap(low, high))}
    if not np.allclose(routes['waist'], linked[valid, -1].min((1, 2)), rtol=0, atol=1e-7):
        raise ValueError('Waist registration mismatch')
    beyond = np.zeros(len(frame), dtype=bool)
    for key, roots in torso['roots'].items():
        base = np.array(roots)
        world = base @ frame.transpose(0, 2, 1) + (origin+shift[valid])[:, None]
        beyond |= (world[..., 2] >= wall).any(1)
        if key+'Link' in torso['hits'][0]:
            routes[key+'Link'] = np.minimum(free, gap(base, high))
        routes[key+'Direct'] = gap(base, ends)
    if set(routes) != set(torso['hits'][0]):
        raise ValueError('Mismatch in path keys')
    keep = ~(beyond | np.array(torso['pastWall']))
    def windows(mask):
        original = np.zeros(len(valid), dtype=bool)
        original[valid] = keep & mask
        return original.reshape(-1, study.N).any(1)

    result = {}
    for key, distance in routes.items():
        parts = [h[key] for h in torso['hits']]
        crossing = np.array([bool(p) for p in parts])
        if len(parts) != len(distance) or not np.isfinite(distance).all():
            raise ValueError('Missing route data')
        union = [crossing | (distance <= probe) for probe in PROBES]
        main = windows(union[1])
        result[key] = dict(beforeFilter=int(union[1].sum()), arms=int((keep & (distance <= 50)).sum()),
            trunk=sum(1 for p, k in zip(parts, keep) if k and 'trunk' in p),
            head=sum(1 for p, k in zip(parts, keep) if k and 'head' in p),
            frames=[int((keep & m).sum()) for m in union],
            windows=[int(windows(m).sum()) for m in union],
            byClip={k: int(main[labels == k].sum()) for k in sorted(set(labels.tolist()))},
            minArmMm=round(float(distance[keep].min()), 2))
    target = elbows[valid] & keep
    coverage = dict(inWaistWindows=int(elbows.sum()), previous=int(elbows[valid].sum()),
                    retained=int(target.sum()), intervals=int(windows(target).sum()),
                    near50=int((target & (routes['backShoulderDirect'] <= 50)).sum()),
                    minArmMm=round(float(routes['backShoulderDirect'][target].min()), 2) if target.any() else None)
    return dict(elbows=coverage, frames=int(keep.sum()), windows=int(windows(keep).sum()), rootsBeyond=int(beyond.sum()),
                complete=int(np.sum(np.bincount(np.flatnonzero(valid)[keep]//study.N, minlength=len(labels)) == study.N)),
                bodyBeyond=sum(torso['pastWall']),
                routes=result)


def report(original, raised):
    prior = json.loads((ROOT/study.OUTPUT).read_bytes())
    if prior['sources'] != study.sources():
        raise ValueError('Changed source hashes')
    cases = {str(kg): study.starts(kg, original, raised) for kg in (60, 120)}
    recordings, counts = study.recordings()
    if counts != prior['inputs']:
        raise ValueError('Changed recordings')
    schedule = [(k, i) for k, (w, _, _) in recordings.items() for i in range(0, len(w)-study.N+1, study.N)]
    data = study.prepare(recordings, schedule, 0)
    elbows = elbow_mask(recordings, schedule)
    motion = {kg: movement(data, geo, prior['disjoint']['cases'][kg], elbows) for kg, geo in cases.items()}
    coarse, a = static(cases, 32)
    fine, b = static(cases, 64)
    changed = {k: sum(set(x['hits'][k]) != set(y['hits'][k]) for x, y in zip(a, b, strict=True))
               for k in a[0]['hits']}
    preview = {s['pose']: s['preview'] for s in b if s['preview']}
    return dict(sources=sources(), probes=PROBES, preview=preview, motion=motion, drawing32=coarse, drawing64=fine,
                changedParts=changed)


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
