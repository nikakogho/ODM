"""Replay drawn limbs on individual elbows-high frames. Save only aggregate counts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import torso_routes as routes, hand_replay as hand

line = routes.study
rig = hand.rig
ROOT = routes.ROOT
OUTPUT = 'project/reach-paths.json'
JS = 'scripts/reach_paths.js'
MODES = ['pooled', 'original', 'turned', 'midpoint', 'both']
ROUTES = ['shoulder', 'waist']


def sources():
    files = [JS, 'scripts/reach_paths.py', routes.OUTPUT, 'desk/hand.js', 'scripts/hand_replay.py']
    return {**routes.sources(), **{p: sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}


def registration(w):
    l, r, f = w.transpose(1, 0, 2)
    x = rig.unit(r-l)
    y = rig.unit(np.cross(x, f-r))
    z = np.cross(y, x)
    across = rig.unit((x[0]*[1, 1, 0])[None])[0]
    up = [0., 0., 1.]
    level = np.stack((across, up, np.cross(up, across)), 1)
    basis = level.T @ np.stack((x, y, z), 2)
    if not np.allclose(basis @ basis[0].T, line.turns.motion(l, r, f)[1]):
        raise ValueError('Waist motion changed')
    return basis


def frames():
    recordings, _ = line.recordings()
    n = line.N
    schedule = [(k, i) for k, (w, _, _) in recordings.items() for i in range(0, len(w)-n+1, n)]
    mask = routes.elbow_mask(recordings, schedule)
    data = line.prepare(recordings, schedule, 0)
    rows, basis, starts = [], [], []
    for clip in recordings:
        raw = rig.source.load(clip, rig.LABELS+hand.EXTRA)
        valid = np.logical_and.reduce([np.isfinite(raw[k]).all(1) for k in rig.LABELS])
        directions, _ = hand.directions(raw, valid)
        projected = rig.project(raw)[0]
        v = rig.features(projected)[0]
        lookup = np.full(len(valid), -1)
        lookup[valid] = np.arange(len(v))
        centered = dict(raw)
        for s in 'LR':
            centered[s+'WRA'] = (raw[s+'WRA']+raw[s+'WRB'])/2
        projected_mid, _ = rig.project(centered)
        mid = {s: rig.unit(projected_mid[s+'WRA']-projected_mid[s+'ELB']) for s in 'LR'}
        for s in 'LR':
            # The original and midpoint directions must retain their mutual angle after projection.
            a = rig.unit(raw[s+'WRA'][valid]-raw[s+'ELB'][valid])
            b = rig.unit(centered[s+'WRA'][valid]-raw[s+'ELB'][valid])
            ref = rig.unit(projected[s+'WRA']-projected[s+'ELB'])
            if not np.allclose(rig.dot(a,b), rig.dot(ref,mid[s]), rtol=0, atol=1e-9):
                raise ValueError('Wrist directions in different frames')
        for name, start in schedule:
            if name != clip:
                continue
            w = recordings[clip][0][start:start+n]
            if not np.isfinite(w).all():
                continue
            offset = len(starts)*n
            starts.append(start)
            basis.append(registration(w))
            for index in np.flatnonzero(mask[offset:offset+n]):
                i = lookup[start+index]
                if i < 0:
                    raise ValueError('Missing pose input')
                rows.append(dict(pose=hand.replay.pose(v[i]), cases={},
                                 mid={s: mid[s][i].tolist() for s in 'LR'},
                                 hands={s: directions[s][i].tolist() for s in 'LR'}))
    frames = np.concatenate(basis)[mask]
    arms = data[2][mask]-data[0][mask, None, None]
    if len(rows) != 304 or not np.allclose(frames.transpose(0, 2, 1) @ routes.basis(arms),
            [np.stack((p['pose']['torsoRight'], p['pose']['torsoUp'],
                       np.cross(p['pose']['torsoRight'], p['pose']['torsoUp'])), 1) for p in rows], atol=1e-7):
        raise ValueError('Elbow selection or local torso frame changed')
    # Independent reconstruction from world-space arm markers of the line replay.
    for i, side in enumerate('LR'):
        for label, j in [('mid', 1), ('hands', 2)]:
            local = np.array([p[label][side] for p in rows])
            observed = rig.unit(arms[:, i, j+1]-arms[:, i, j])
            if not np.allclose(np.einsum('fij,fj->fi', frames, local), observed, atol=1e-9, rtol=0):
                raise ValueError('Direction failed world-space cross-check')
    wrists = arms[:, :, 2] @ frames
    for row, pair, roots in zip(rows, wrists, arms[:, :, 0] @ frames, strict=True):
        row['shoulders'] = dict(zip('LR', roots.tolist(), strict=True))
        row['wrist'] = dict(zip('LR', pair.tolist(), strict=True))
    return data, mask, frames, rows


def controls(data, mask, basis, geometry, prior, rows, kg):
    shift, rotation, arms = [x[mask] for x in data[:3]]
    _, _, valid, _ = line.compare(data, geometry)
    eyes, anchors, wall = geometry
    centre = eyes[0].mean(0)
    origin = centre+shift
    points = (eyes[[0, -1]]-centre) @ rotation[:, None].transpose(0, 1, 3, 2)
    low, high = points.transpose(1, 0, 2, 3)
    ends = anchors-origin[:, None]
    # Reconstruct the previous common mask before applying drawn-body exclusions.
    torso = routes.basis(arms-shift[:, None, None])
    inputs = [dict(low=l.tolist(), high=h.tolist(), anchors=a.tolist(), normal=z.tolist(), wall=w)
              for l, h, a, z, w in zip(low@torso, high@torso, ends@torso, torso[:, 2],
                                        wall-origin[:, 2], strict=True)]
    replay = routes.js(frames=inputs)
    kept = valid[mask] & ~np.array(replay['pastWall'])
    for pair in replay['roots'].values():
        placed = np.array(pair) @ torso.transpose(0, 2, 1)+origin[:, None]
        kept &= (placed[..., 2] < wall).all(1)
    if kept.sum() != prior['retained'] or valid[mask].sum() != prior['previous']:
        raise ValueError('Previous wall mask changed')
    for row, l, h, a, z, w in zip(rows, low@basis, high@basis, ends@basis, basis[:, 2],
                                  wall-origin[:, 2], strict=True):
        row['cases'][kg] = dict(low=l.tolist(), high=h.tolist(), anchors=a.tolist(), normal=z.tolist(), wall=w)
    return kept


def summary(table, kg, retained, frames):
    ids = list(table)
    grid = [[frame[kg] for frame in table[k]] for k in ids]
    def matrix(fn):
        return np.array([[fn(x) for x in row] for row in grid], dtype=bool)
    original = np.broadcast_to(retained, (len(ids), len(retained)))
    inside = matrix(lambda x: not any(x[k]['past'] for k in MODES))
    moving = matrix(lambda x: not any(x[k]['past'] for k in MODES[1:]))
    upper = matrix(lambda x: not any(y for k in MODES[1:] for y in x[k]['past']
                                    if not y.endswith(('foot', 'thigh', 'shin'))))
    matched = inside & original
    sets = dict(all=np.ones_like(original), previous=original, common=matched,
                excluded=~original, moving=moving & original, upper=upper & original)

    def describe(select):
        result = dict(scenes=int(select.sum()), frames=int(select.any(0).sum()),
                      byProfile=dict(zip(ids, select.sum(1).tolist(), strict=True)))
        for path in ROUTES:
            values = {}
            for mode in MODES:
                hit = matrix(lambda x: bool(x[mode][path])) & select
                hands = matrix(lambda x: any(y.endswith(('hand', 'thumb')) for y in x[mode][path])) & select
                values[mode] = dict(hits=int(hit.sum()), hand=int(hands.sum()),
                    profiles=int(hit.any(1).sum()), frames=int(hit.any(0).sum()),
                    intervals=int(len(np.unique(frames[hit.any(0)]//line.N))))
                if mode == 'both':
                    if path == 'shoulder':
                        values[mode]['lines'] = {s: int((hit & matrix(lambda x: s in x[mode]['lines'])).sum())
                                                 for s in 'LR'}
                    values[mode]['byProfile'] = dict(zip(ids, hit.sum(1).tolist(), strict=True))
                    values[mode]['parts'] = {name: sum(name in grid[i][j][mode][path] for i,j in zip(*np.where(hit)))
                        for name in sorted({p for i,j in zip(*np.where(hit)) for p in grid[i][j][mode][path]})}
            result[path] = values
        return result
    out = {k: describe(v) for k,v in sets.items()}
    paired = matched & matrix(lambda x: not x['shifted']['past'])
    out['wristShift'] = dict(scenes=int(paired.sum()))
    for side in 'LR':
        distance = [grid[i][j]['shifted']['shift'][side] for i,j in zip(*np.where(paired))]
        out['wristShift'][side] = np.percentile(distance, [10,50,90]).round(2).tolist() if distance else []
    for path in ROUTES:
        out['wristShift'][path] = {k: int((paired & matrix(lambda x: bool(x[k][path]))).sum())
                                   for k in ('both','shifted')}
    relocated = paired & matrix(lambda x: not x['relocated']['past'])
    out['shoulderShift'] = dict(scenes=int(relocated.sum()))
    for side in 'LR':
        distances = [grid[i][j]['relocated']['shift'][side] for i,j in zip(*np.where(relocated))]
        out['shoulderShift'][side] = np.percentile(distances,[10,50,90]).round(2).tolist() if distances else []
    for path in ROUTES:
        out['shoulderShift'][path] = {k: int((relocated & matrix(lambda x: bool(x[k][path]))).sum())
                                      for k in ('both','shifted','relocated')}
    out['wall'] = {}
    for mode in MODES:
        past = [grid[i][j][mode] for i,j in zip(*np.where(original))]
        names = sorted({p for r in past for p in r['past']})
        out['wall'][mode] = dict(counts={p: sum(p in r['past'] for r in past) for p in names},
                                  excess=np.percentile([r['excess'] for r in past],[0,50,100]).round(1).tolist())
    for path in ROUTES:
        initial = matrix(lambda x: bool(x['original'][path]))
        final = matrix(lambda x: bool(x['both'][path]))
        out['common'][path]['paired'] = dict(added=int((~initial & final & matched).sum()),
                                             cleared=int((initial & ~final & matched).sum()),
                                             persisted=int((initial & final & matched).sum()))
    return out


def report(original, raised, resolution):
    prior = json.loads((ROOT/routes.OUTPUT).read_bytes())
    if prior['sources'] != routes.sources():
        raise ValueError('Changed prior study')
    data, mask, basis, rows = frames()
    keep = {}
    for kg in ('60', '120'):
        geometry = line.starts(int(kg), original, raised)
        keep[kg] = controls(data, mask, basis, geometry, prior['motion'][kg]['elbows'], rows, kg)
    table = json.loads(subprocess.check_output(['node', JS], cwd=ROOT, text=True,
                       input=json.dumps(dict(rows=rows, resolution=resolution), allow_nan=False)))
    if len(table) != 13 or any(len(v) != len(rows) for v in table.values()):
        raise ValueError('Incomplete profile replay')
    shoulders = np.array([[r['shoulders'][s] for s in 'LR'] for r in rows])
    span = np.linalg.norm(shoulders[:, 1]-shoulders[:, 0], axis=1)
    height = np.linalg.norm(shoulders.mean(1), axis=1)
    return dict(sources=sources(), resolution=resolution, modes=MODES,
                shoulderSpanMm=np.percentile(span,[10,50,90]).round(2).tolist(),
                shoulderHeightMm=np.percentile(height,[10,50,90]).round(2).tolist(),
                cases={kg: summary(table, kg, kept, np.flatnonzero(mask)) for kg, kept in keep.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--raised', type=Path, required=True)
    parser.add_argument('--resolution', type=int, choices=(16,32,64), default=32)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report(args.original, args.raised, args.resolution)
    with args.output.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
