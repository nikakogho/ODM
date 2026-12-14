"""Predict unused torso marker positions across recordings. Save errors only."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scripts import torso_markers as torso

TARGETS = ('STRN', 'T10', 'RBAC')
METHODS = ('pelvis', 'shoulders', 'chest')
rig = torso.rig


def local(points, raw):
    # Use the same pelvis basis as rig.project, without altering its validity mask.
    keep = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
    d = {k: v[keep] for k, v in raw.items()}
    x = rig.unit(d['RBWT']-d['LBWT'])
    v = d['RFWT']-d['RBWT']
    y = rig.unit(np.cross(x, v))
    z = np.cross(y, x)
    origin = .5*(d['RBWT']+d['LBWT']+v)
    def project(key):
        delta = d[key]-origin
        return np.stack((rig.dot(delta, x)+.5*rig.dot(v, x), rig.dot(delta, y), rig.dot(delta, z)), axis=1)
    for k in rig.LABELS:
        np.testing.assert_allclose(points[k], project(k), atol=1e-10, rtol=0)
    return {k: project(k) for k in TARGETS}


def inputs():
    if set(TARGETS).intersection(rig.LABELS):
        raise ValueError('Target used to define an input')
    data = {}
    for clip in rig.source.PLAN['files']:
        raw = rig.source.load(clip, [*rig.LABELS, *TARGETS])
        points, _ = rig.project(raw)
        mask, counts = torso.sampler.scheduled(raw)
        across = points['RSHO']-points['LSHO']
        bases = dict(pelvis=np.broadcast_to(np.eye(3), (counts['kept'], 3, 3)),
                     shoulders=torso.basis((points['RSHO']+points['LSHO'])[mask], across[mask]),
                     chest=torso.basis((points['CLAV']+points['C7'])[mask], across[mask]))
        targets = {k: value[mask] for k, value in local(points, raw).items()}
        data[clip] = bases, targets
    return data


def predict(train_basis, train_target, test_basis):
    if not len(train_basis) or len(train_basis) != len(train_target):
        raise ValueError('Invalid training pair')
    vector = np.einsum('nji,nj->ni', train_basis, train_target).mean(axis=0)
    return test_basis @ vector


def errors(training, testing, key):
    a, x = training
    b, y = testing
    train = np.isfinite(x[key]).all(axis=1)
    test = np.isfinite(y[key]).all(axis=1)
    if not train.any() or not test.any():
        raise ValueError('Missing marker')
    result = {}
    for k in METHODS:
        estimate = predict(a[k][train], x[key][train], b[k][test])
        result[k] = np.linalg.norm(estimate-y[key][test], axis=1)
    # Rotating the fixed prediction cannot recover changes in distance from the pelvis.
    radius = np.linalg.norm(x[key][train], axis=1).mean()
    result['radial'] = np.abs(np.linalg.norm(y[key][test], axis=1)-radius)
    return result


def summary(results):
    n = len(results['chest'])
    if not n or any(len(v) != n or not np.isfinite(v).all() for v in results.values()):
        raise ValueError('Mismatched errors')
    out = dict(n=n)
    for name, values in results.items():
        out[name] = dict(**torso.sampler.stats(values), rmse=round(float(np.sqrt(np.mean(values**2))), 5))
    out['chestCloser'] = int(np.sum(results['chest'] < results['shoulders']))
    return out


def report():
    data = inputs()
    prior = json.loads((torso.ROOT/'project/torso-markers.json').read_bytes())
    if prior['sources'] != torso.hashes():
        raise ValueError('Changed source')
    parts = {k: [] for k in TARGETS}
    clips = {}
    for name, testing in data.items():
        training, = set(data)-{name}
        n = prior['schedule'][name]['kept']
        clips[name] = dict(trainedOn=training, scheduledKept=n, targets={})
        for target in TARGETS:
            if len(testing[1][target]) != n:
                raise ValueError('Changed test grid')
            result = errors(data[training], testing, target)
            parts[target].append(result)
            clips[name]['targets'][target] = summary(result)
    pooled = {key: summary({method: np.concatenate([v[method] for v in runs]) for method in runs[0]})
              for key, runs in parts.items()}
    return dict(scope=__doc__, units='mm', sources={p.relative_to(torso.ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                for p in (Path(__file__), torso.ROOT/'project/torso-markers.json')}, clips=clips, pooled=pooled)


if __name__ == '__main__':
    path = Path(sys.argv[1])
    if path.exists():
        raise FileExistsError('Use a fresh path')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with path.open('x', encoding='utf-8', newline='\n') as dest:
        print(text, file=dest)
