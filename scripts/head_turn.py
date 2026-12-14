"""Probe relative head rotation from the same clips. No anatomical neutral or joint centre is known."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import choice_motion as motion, torso_markers as torso

JS = Path(__file__).with_suffix('.js')
ROOT = motion.survey.ROOT
rig = motion.hand_replay.rig
HEAD = ['LFHD', 'RFHD', 'LBHD', 'RBHD']


def hashes():
    names = ('scripts/head_turn.py', 'scripts/head_turn.js', 'scripts/torso_markers.py',
             'scripts/choice_motion.py', 'scripts/choice_motion.js', 'project/choice-motion.json')
    return {**motion.hashes(), **{n: sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def head_frame(points):
    lf, rf, lb, rb = (points[k] for k in HEAD)
    right = rig.unit((rf-lf)+(rb-lb))
    forward = (lf-lb)+(rf-rb)
    up = rig.unit(np.cross(forward, right))
    return np.stack((right, up, np.cross(right, up)), axis=2)


def lengths(points):
    return np.stack([np.linalg.norm(points[a]-points[b], axis=1) for a, b in combinations(HEAD, 2)], axis=1)


def project_extra(raw, points):
    # Same valid indices and pelvis frame as rig.project. Head gaps must not shift the clock.
    valid = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
    a, b, c = (raw[k][valid] for k in ('LBWT', 'RBWT', 'RFWT'))
    x = rig.unit(b-a)
    y = rig.unit(np.cross(x, c-b))
    z = np.cross(y, x)
    origin = (a+c)/2

    def local(key):
        v = raw[key][valid]-origin
        return np.stack((rig.dot(v,x)+.5*rig.dot(c-b,x), rig.dot(v,y), rig.dot(v,z)), axis=1)
    for k in rig.LABELS:
        np.testing.assert_allclose(local(k), points[k], atol=1e-9, rtol=0)
    return {k: local(k) for k in HEAD}


def samples():
    replay = motion.hand_replay.replay
    schedule, baseline = replay.sample()
    tracks = {}
    for clip, counts in schedule.items():
        raw = rig.source.load(clip, rig.LABELS+HEAD)
        selected, check = replay.scheduled(raw)
        points, _ = rig.project(raw)
        directions = rig.features(points)[0][selected]
        points.update(project_extra(raw, points))
        if check != counts or [replay.pose(v) for v in directions] != [p for c, _, p in baseline if c==clip]:
            raise ValueError('Sample alignment changed')
        complete = np.logical_and.reduce([np.isfinite(points[k][selected]).all(axis=1) for k in HEAD])
        d = {k: v[selected][complete] for k, v in points.items()}
        shoulders = torso.basis((d['LSHO']+d['RSHO'])/2, d['RSHO']-d['LSHO'])
        relative = shoulders.transpose(0, 2, 1) @ head_frame(d)
        np.testing.assert_allclose(np.linalg.det(relative), 1, atol=1e-9, rtol=0)
        tracks[clip] = relative, lengths(d)
    diagnostics, frames = {}, []
    for clip, (relative, sides) in tracks.items():
        other, = set(tracks)-{clip}
        training, distances = tracks[other]
        reference = np.median(distances, axis=0)
        clean = (abs(distances / reference - 1) <= .10).all(axis=1)
        keep = (abs(sides / reference - 1) <= .10).all(axis=1)
        zero = torso.rotation(training[clean])
        rotations = relative @ zero.T
        n = len(rotations)
        diagnostics[clip] = dict(scheduled=schedule[clip]['kept'], complete=n, reference=other,
                                 referenceUsed=int(clean.sum()), consistent=int(keep.sum()),
                                 omitted=schedule[clip]['kept']-n,
                                 angles=torso.angular(np.broadcast_to(np.eye(3), rotations[keep].shape),
                                                      rotations[keep])['frameDegrees'])
        frames.extend((clip, bool(ok), mat.tolist()) for ok, mat in zip(keep, rotations, strict=True))
    return diagnostics, frames


def worker(p, matrices):
    task = subprocess.run(['node', str(JS)], text=True, capture_output=True, timeout=320, check=True,
                          input=json.dumps(dict(profile=p, rotations=matrices), allow_nan=False))
    rows = json.loads(task.stdout)
    for n in motion.GRIDS:
        for k in motion.LAYOUTS:
            if len(rows[n][k]['turns']) != len(matrices):
                raise ValueError('Missing replay scores')
    return rows


def summary(parts, indices):
    out = dict(times=len(indices), n=len(indices)*len(parts))
    for n in motion.GRIDS:
        result = out[n] = {}
        for k in motion.LAYOUTS:
            subset = [p[n][k] for p in parts]
            item = result[k] = dict(fixedHead=sum(r['head'] for r in subset)*len(indices),
                                    fixedNeck=sum(r['neck'] for r in subset)*len(indices))
            for j, pivot in enumerate(('base','upper')):
                pairs = [(r['head'], r['turns'][i][j], r['neck']) for r in subset for i in indices]
                item[pivot] = dict(head=sum(b for _, b, _ in pairs), headOrNeck=sum(b or c for _, b, c in pairs),
                                   added=sum(b and not a for a, b, _ in pairs),
                                   cleared=sum(a and not b for a, b, _ in pairs),
                                   times=sum(any(r['turns'][i][j] for r in subset) for i in indices))
            item['both'] = sum(all(r['turns'][i]) for r in subset for i in indices)
    return out


def report():
    before = hashes()
    diagnostics, frames = samples()
    profiles = motion.selected()
    with ThreadPoolExecutor(max_workers=5) as pool:
        parts = list(pool.map(lambda p: worker(p, [r[2] for r in frames]), profiles))
    def groups(clip=None):
        ids = [i for i, (c, _, _) in enumerate(frames) if clip is None or clip==c]
        return dict(complete=summary(parts, ids), consistent=summary(parts, [i for i in ids if frames[i][1]]))
    saved = json.loads((ROOT/'project/choice-motion.json').read_bytes())
    for n in motion.GRIDS:
        for key in motion.LAYOUTS:
            fixed = sum(p[n][key]['head'] or p[n][key]['neck'] for p in parts)
            if fixed * 662 != saved['sampled'][n][key]['original']['head']:
                raise ValueError('Rigid control changed')
    if before != hashes():
        raise ValueError('Source changed')
    return dict(sources=before, diagnostics=diagnostics, builds=len(parts), pooled=groups(),
                byClip={c: groups(c) for c in diagnostics})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh destination')
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(data, indent=2, allow_nan=False), file=dest)
