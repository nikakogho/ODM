"""Check connected shoulder motion on a different climb and replay the disputed reach."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import reach_paths as reach

ROOT = reach.ROOT
OUTPUT = 'project/shoulder-travel.json'
JS = 'scripts/shoulder_travel.js'
rig = reach.rig
unit = rig.unit
EXTRA = ['LUPA', 'RUPA', 'LFRM', 'RFRM', 'LWRB', 'RWRB', 'T10', 'RBAC']
METHODS = ('fixed', 'pivot')
BASES = ('chest', 'back')


def sources():
    names = ['scripts/shoulder_travel.py', JS, reach.OUTPUT]
    return {**reach.sources(), **{n: sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def norm(x):
    return np.linalg.norm(x, axis=-1)


def frame(p, method):
    # Pelvis coordinates are right, up, forward. No shoulder or wrist defines this frame.
    up = unit(p['C7']-p['T10'])
    if method == 'chest':
        right = unit(np.cross(up, p['CLAV']-p['C7']))
    elif method == 'back':
        forward = unit(np.cross(p['RBAC']-p['C7'], up))
        right = np.cross(up, forward)
    else:
        raise ValueError(method)
    basis = np.stack((right, up, np.cross(right, up)), axis=2)
    if not np.allclose(np.linalg.det(basis), 1):
        raise ValueError('Invalid trunk frame')
    return basis


def load(name):
    raw = rig.source.load(name, rig.LABELS+EXTRA)
    valid = np.logical_and.reduce([np.isfinite(v).all(1) for v in raw.values()])
    d = {k: v[valid] for k,v in raw.items()}
    x = unit(d['RBWT']-d['LBWT'])
    v = d['RFWT']-d['RBWT']
    y = unit(np.cross(x, v))
    origin = (d['LBWT']+d['RBWT']+v-x*rig.dot(v,x)[:,None])/2
    basis = np.stack((x, y, np.cross(y, x)), axis=2)
    points = {k: np.einsum('fi,fij->fj', a-origin, basis) for k,a in d.items()}
    return points, np.flatnonzero(valid), len(valid)


def features(p, method, side):
    basis = frame(p, method)
    base = (p['C7']+p['CLAV'])/2
    def local(v):
        return np.einsum('fi,fij->fj', v, basis)
    elbow = p[side+'ELB']
    wrist = (p[side+'WRA']+p[side+'WRB'])/2
    return dict(upper=unit(local(elbow-p[side+'UPA'])), fore=unit(local(p[side+'FRM']-elbow)),
                shoulder=local(p[side+'SHO']-base), wrist=local(wrist-base), elbow=local(elbow-base))


def fit(x, y, test):
    def design(a):
        return np.column_stack((np.ones(len(a)), a))
    coeff, _, rank, _ = np.linalg.lstsq(design(x), y, rcond=None)
    if rank != x.shape[1]+1:
        raise ValueError('Rank deficient marker comparison')
    return design(test) @ coeff


def predict(train, test):
    # Only two marker directions from the new clip. Targets and lengths come from training.
    fixed = np.broadcast_to(train['shoulder'].mean(0), test['upper'].shape)
    pivot = unit(fit(train['upper'], train['shoulder'], test['upper']))*norm(fixed[0])
    def segment(feature, a, b):
        delta = train[b]-train[a]
        return unit(fit(train[feature], delta, test[feature]))*np.median(norm(delta))
    distal = segment('upper', 'shoulder', 'elbow') + segment('fore', 'elbow', 'wrist')
    return {key: dict(shoulder=s, wrist=s+distal) for key, s in zip(METHODS, (fixed, pivot))}


def stats(values):
    return np.percentile(values, [10, 50, 90], axis=0).round(2).tolist() if len(values) else []


def evaluate(train, test, method):
    estimates, targets = {}, {}
    for side in 'LR':
        a, b = (features(p, method, side) for p in (train, test))
        estimates[side] = predict(a, b)
        targets[side] = {k:b[k] for k in ('shoulder','wrist')}
        # Diagnostic using the actual test directions, including the target markers.
        # This isolates the distal angle error. It is not a held-out prediction.
        observed = sum(unit(b[end]-b[start])*np.median(norm(a[end]-a[start]))
                       for start, end in [('shoulder','elbow'), ('elbow','wrist')])
        targets[side]['observedDirections'] = b['wrist']
        for key in METHODS:
            estimates[side][key]['observedDirections'] = estimates[side][key]['shoulder']+observed
    def summarize(mask):
        result = dict(frames=int(mask.sum()))
        for target in ('shoulder', 'wrist', 'observedDirections'):
            err = {}
            for key in METHODS:
                per_side = [norm(estimates[s][key][target]-targets[s][target])[mask] for s in 'LR']
                err[key] = np.stack(per_side, 1)
            result[target] = {k: stats(v.ravel()) for k,v in err.items()}
            result[target]['improved'] = int((err['pivot'] < err['fixed']).sum())
            result[target]['perSideMedian'] = {k: stats(v)[1] if mask.any() else [] for k,v in err.items()}
        return result
    return estimates, summarize


def study():
    clips = {k: load(k) for k in rig.source.PLAN['files']}
    recordings, _ = reach.line.recordings()
    n = reach.line.N
    schedule = [(k, i) for k, (w, _, _) in recordings.items() for i in range(0, len(w)-n+1, n)]
    group = reach.routes.elbow_mask(recordings, schedule)
    raw_indices = np.concatenate([np.arange(i, i+n) for k,i in schedule
                                  if np.isfinite(recordings[k][0][i:i+n]).all()])[group]
    labels = np.repeat([k for k,i in schedule if np.isfinite(recordings[k][0][i:i+n]).all()], n)[group]
    if set(labels) != {'01_04'} or len(raw_indices) != 304:
        raise ValueError('Changed reach group')
    results, motion = {}, {}
    def movement(estimates, mask):
        return {s: {mode: unit(estimates[s][mode]['shoulder'][mask]) for mode in METHODS} for s in 'LR'}
    for k, (test, index, total) in clips.items():
        other, = [s for s in clips if s != k]
        train = clips[other][0]
        raised = np.isin(index, raw_indices) & (k == '01_04')
        high = [test[s+'WRA'][:,1] > test[s+'SHO'][:,1] for s in 'LR']
        groups = dict(all=np.ones(len(index), bool), low=~(high[0]|high[1]), both=high[0]&high[1],
                      elbows=raised)
        res = dict(training=other, total=total, used=len(index))
        span = norm(test['LSHO']-test['RSHO'])
        res['spanMm'] = {name: stats(span[m]) for name,m in groups.items()}
        for method in BASES:
            estimates, summary = evaluate(train, test, method)
            res[method] = {name: summary(m) for name,m in groups.items()}
            if raised.any():
                motion[method] = movement(estimates, raised)
                outside = np.abs(index[:, None]-raw_indices[None, :]).min(1) > 120
                subset = {key: v[outside] for key,v in test.items()}
                within, describe = evaluate(subset, test, method)
                res[method]['buffered'] = describe(raised)
                res['withinTraining'] = dict(used=int(outside.sum()), both=int((outside & groups['both']).sum()))
                motion[method+'Within'] = movement(within, raised)
                motion['indices'] = np.flatnonzero(np.isin(raw_indices,index))
                if not np.array_equal(raw_indices[motion['indices']], index[raised]):
                    raise ValueError('Changed ordering')
        results[k] = res
    return results, motion


def replay(motion, original, raised, resolution):
    data, mask, basis, rows = reach.frames()
    prior = json.loads((ROOT/reach.routes.OUTPUT).read_bytes())
    keep = {}
    for kg in ('60', '120'):
        geometry = reach.line.starts(int(kg), original, raised)
        keep[kg] = reach.controls(data, mask, basis, geometry, prior['motion'][kg]['elbows'], rows, kg)
    indices = motion.pop('indices')
    selected = [rows[i] for i in indices]
    for j,row in enumerate(selected):
        row['changes'] = {name: {s: {mode: v[j].tolist() for mode,v in side.items()}
                                 for s,side in methods.items()} for name,methods in motion.items()}
    table = json.loads(subprocess.check_output(['node', JS], cwd=ROOT, text=True,
                       input=json.dumps(dict(rows=selected, resolution=resolution), allow_nan=False)))
    if len(table) != 13 or any(len(v) != len(selected) for v in table.values()):
        raise ValueError('Incomplete replay')
    return table, {kg:k[indices] for kg,k in keep.items()}


def summarize(table, keep):
    keys = list(next(iter(table.values()))[0])
    result = {}
    def read(key, fn):
        return np.array([[fn(item[key]) for item in group] for group in table.values()])
    for kg, previous in keep.items():
        wall = {k:read(k, lambda x:x[kg]['past']) for k in keys}
        matched = previous & ~np.logical_or.reduce(list(wall.values()))
        def row(key, subset):
            wrist = read(key, lambda x:x['wrist'])
            inside = read(key, lambda x:bool(x['inside']))
            joined = read(key, lambda x:not x['unconfirmed'])
            shoulder = read(key, lambda x:x[kg]['shoulder'])
            waist = read(key, lambda x:x[kg]['waist'])
            return dict(scenes=int(subset.sum()), frames=int(subset.any(0).sum()),
                        profiles=int(subset.any(1).sum()), wristMm=stats(wrist[subset].ravel()),
                        intrusions=int((subset & inside).sum()), unconfirmed=int((subset & ~joined).sum()),
                        shoulder=int((subset & shoulder).sum()), waist=int((subset & waist).sum()),
                        shoulderAndInside=int((subset & shoulder & inside).sum()),
                        shoulderJoinedOutside=int((subset & shoulder & ~inside & joined).sum()))
        pairs = {}
        for k in keys[1:]:
            subset = previous & ~wall['fixed'] & ~wall[k]
            pairs[k] = {m:row(m, subset) for m in ('fixed', k)}
        result[kg] = dict(previous=int(previous.sum()), pairs=pairs,
                          all={k:row(k, np.ones_like(matched)) for k in keys},
                          own={k:row(k, previous & ~wall[k]) for k in keys},
                          common={k:row(k, matched) for k in keys})
    return result


def report(original, raised, resolution):
    prior = json.loads((ROOT/reach.OUTPUT).read_bytes())
    if prior['sources'] != reach.sources():
        raise ValueError('Changed preceding reach comparison')
    comparisons, changes = study()
    table, keep = replay(changes, original, raised, resolution)
    cases = summarize(table, keep)
    for kg,case in cases.items():
        control = prior['cases'][kg]
        if case['all']['fixed']['scenes'] != control['all']['scenes']:
            raise ValueError('Incomplete raised group')
        if resolution == prior['resolution']:
            for path in ('shoulder','waist'):
                if case['all']['fixed'][path] != control['all'][path]['both']['hits']:
                    raise ValueError('Changed fixed arm drawing')
    return dict(sources=sources(), resolution=resolution, markers=comparisons, drawings=cases)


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
