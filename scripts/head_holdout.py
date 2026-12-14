"""Predict each fourth head marker using the other three and calibration from the other clip."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scripts import head_turn as head

ROOT, rig = head.ROOT, head.rig
METHODS = ('static','base','upper','fitted','moving')


def hashes():
    names = ('scripts/head_holdout.py','project/head-turn.json','project/rig-profiles.json')
    return {**head.hashes(), **{n: sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def inputs():
    old = json.loads((ROOT/'project/head-turn.json').read_bytes())
    if old['sources'] != head.hashes():
        raise ValueError('Changed replay sources')
    data = {}
    for clip, reference in old['diagnostics'].items():
        raw = rig.source.load(clip, rig.LABELS+head.HEAD)
        mask, counts = head.motion.hand_replay.replay.scheduled(raw)
        points, _ = rig.project(raw)
        extra = head.project_extra(raw, points)
        mid = ((points['LSHO']+points['RSHO'])/2)[mask]
        across = (points['RSHO']-points['LSHO'])[mask]
        basis = head.torso.basis(mid, across)
        markers = np.stack([np.einsum('nji,nj->ni', basis, extra[k][mask]-mid) for k in head.HEAD], axis=1)
        complete = np.isfinite(markers).all(axis=(1,2))
        if counts['kept'] != reference['scheduled'] or complete.sum()!=reference['complete']:
            raise ValueError('Changed clock')
        data[clip] = markers[complete], np.linalg.norm(across[complete],axis=1)
    return data


def triangle(points):
    if points.shape[1:] != (3,3):
        raise ValueError('Need three inputs')
    a, b, c = points.transpose(1,0,2)
    x = rig.unit(b-a)
    z = rig.unit(np.cross(x,c-a))
    rotation = np.stack((x,np.cross(z,x),z),axis=2)
    np.testing.assert_allclose(np.linalg.det(rotation), 1, atol=1e-9, rtol=0)
    return rotation, points.mean(axis=1)


def distances(points):
    return np.stack([np.linalg.norm(points[:,i]-points[:,j],axis=1) for i,j in combinations(range(3),2)], axis=1)


def fit_pivot(rotation, centres):
    # A fixed point P in shoulder coordinates and a fixed local offset v give centre = P + R v.
    system = np.concatenate((np.broadcast_to(np.eye(3),rotation.shape),rotation),axis=2)
    solution, _, rank, _ = np.linalg.lstsq(system.reshape(-1,6), centres.ravel(), rcond=None)
    if rank != 6:
        raise ValueError('Unidentifiable pivot')
    return solution[:3]


def predict(train, target, test, span, ratios):
    ra, ca = triangle(train)
    rb, cb = triangle(test)
    fitted = fit_pivot(ra,ca)
    def estimate(a,b):
        offset = np.einsum('nji,nj->ni',ra,target-a).mean(axis=0)
        return b + rb @ offset
    result = dict(static=np.broadcast_to(target.mean(axis=0),cb.shape), moving=estimate(ca,cb),
                  fitted=estimate(fitted,fitted))
    for key, ratio in ratios.items():
        pivot = np.array([0, ratio*span, 0])
        result[key] = estimate(pivot,pivot)
    return result


def compare(training, testing, held, ratios):
    a, span = training
    b, _ = testing
    first, second = np.delete(a,held,axis=1), np.delete(b,held,axis=1)
    reference = np.median(distances(first),axis=0)
    def keep(points):
        return (abs(distances(points)/reference-1)<=.10).all(axis=1)
    fit, test = keep(first), keep(second)
    guesses = predict(first[fit],a[fit,held],second,np.median(span[fit]),ratios)
    errors = {k:np.linalg.norm(y-b[:,held],axis=1) for k,y in guesses.items()}
    return int(fit.sum()), errors, {k:v[test] for k,v in errors.items()}


def summary(rows):
    values = {k:np.concatenate([r[k] for r in rows]) for k in METHODS}
    n = len(values['moving'])
    out = dict(n=n)
    for k,x in values.items():
        if not n or len(x)!=n or not np.isfinite(x).all():
            raise ValueError('Invalid errors')
        out[k] = dict(median=round(float(np.median(x)),2), p90=round(float(np.percentile(x,90)),2),
                      rmse=round(float(np.sqrt(np.mean(x*x))),2), movingCloser=int((values['moving']<x).sum()))
    return out


def report():
    before = hashes()
    profiles = json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']
    p, = [row for row in profiles if row['id']=='middle']
    ratios = {key:(p['torso']-p['shoulderHeight']+h*p['stature']/640)/p['shoulderWidth']
              for key,h in [('base',3),('upper',18)]}
    data = inputs()
    result = dict(sources=before, units='mm', clips={})
    all_rows, clean_rows = [], []
    for name, test in data.items():
        other, = set(data)-{name}
        clip = result['clips'][name] = dict(trainedOn=other, markers={})
        full, clean = [], []
        for i, key in enumerate(head.HEAD):
            n, errors, kept = compare(data[other], test, i, ratios)
            clip['markers'][key] = dict(train=n, complete=summary([errors]), consistent=summary([kept]))
            full.append(errors)
            clean.append(kept)
        clip.update(complete=summary(full), consistent=summary(clean))
        all_rows.extend(full)
        clean_rows.extend(clean)
    result.update(complete=summary(all_rows), consistent=summary(clean_rows))
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new destination')
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(result, indent=2, allow_nan=False), file=dest)
