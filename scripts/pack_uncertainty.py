"""Stress fixed proxy arrangements under correlated changes within each mass line."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import ceil
from pathlib import Path
import numpy as np
from scripts import pack_distribution as study, block_fit as fit, block_volume as volume

ROOT = study.ROOT
STRESS = (.1,.25)


def hashes():
    files = ('scripts/pack_uncertainty.py','project/pack-distribution.json')
    return {**study.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def corners(rows):
    keys = [r['name'] if r['group']=='electrical' else r['group'] for r in rows]
    labels = sorted(set(keys))
    if len(labels)!=9:
        raise ValueError('Changed groups')
    signs = np.array(list(product((-1,1),repeat=len(labels))))
    return signs[:,[labels.index(k) for k in keys]]


def positions(placed,capacity,separation):
    points = np.empty((32,len(placed),3))
    sides = np.empty(len(placed))
    for i,side,b in placed:
        x,y,z = (np.add(b[:3],b[3:])-capacity)/2
        signs = np.repeat(study.FLIPS,4,axis=0) if side==0 else np.tile(study.FLIPS,(4,1))
        points[:,i] = np.tile(signs*(z,y,-x),(2,1))
        sides[i] = 2*side-1
        points[:16,i,0] += separation*sides[i]
        points[16:,i,0] -= separation*sides[i]
    return points,sides


def scores(placed,capacity,separation,masses,signs):
    points,sides = positions(placed,capacity,separation)
    shape = points.transpose(1,0,2).reshape(len(masses),-1)
    def evaluate(weights):
        averages = (weights/weights.sum(axis=1,keepdims=True))@shape
        distances = np.linalg.norm(averages.reshape(-1,32,3),axis=2)
        return np.max(distances,axis=0),np.max(np.abs(weights@sides))
    radius,gap = evaluate(masses[None,:])
    old_masses,old_offsets = study.variants(placed,capacity,masses,separation)
    if (not np.allclose(np.linalg.norm(old_offsets,axis=1),radius,rtol=0,atol=1e-7)
        or abs(abs(old_masses[0]-old_masses[1])-gap)>1e-7):
        raise ValueError('Reference mismatch')
    out = [dict(distanceMm=round(float(v),6),gapKg=round(float(gap),6)) for v in radius]
    for t in STRESS:
        distance,worst = evaluate(masses*(1+t*signs))
        if np.any(distance+1e-7<radius) or worst+1e-7<gap:
            raise ValueError('Stress missed nominal')
        for row,d in zip(out,distance,strict=True):
            row[str(round(t*100))] = dict(distanceMm=round(float(d),6),gapKg=round(float(worst),6))
    return out


def report():
    before = hashes()
    ref = json.loads((ROOT/'project/pack-distribution.json').read_bytes())
    if ref['sources']!=study.hashes():
        raise ValueError('Stale packing study')
    case = json.loads((ROOT/'project/block-fit.json').read_bytes())['smallest']
    capacity = tuple(case['mm'])
    rows = volume.entries()
    items = [tuple(ceil(v) for v in d) for d in volume.sizes(rows)]
    weights = np.array([v['mass_kg'] for v in rows])
    signs = corners(rows)
    def evaluate(arrangement):
        fit.verify(items,capacity,arrangement)
        return scores(arrangement,capacity,ref['halfSpacingMm'],weights,signs)
    original = evaluate(fit.pack(items,capacity,case['order']))
    options = []
    for a,b in study.partitions(items,weights,capacity):
        left = study.one_bin(items,capacity,a)
        if not left:
            continue
        right = study.one_bin(items,capacity,b)
        if right:
            options.extend(evaluate([(i,s,v) for s,part in enumerate((left,right)) for i,v in part]))
    if len(options)!=ref['verified']*ref['orientations'] or before!=hashes():
        raise ValueError('Changed choices')
    nearest = lambda r:(r['distanceMm'],r['gapKg'])
    lightest = lambda r:(r['gapKg'],r['distanceMm'])
    selected = dict(original=min(original,key=nearest),closestMass=min(options,key=lightest),
                    closestCentre=min(options,key=nearest))
    for k,v in selected.items():
        if v['gapKg']!=ref[k]['gapKg'] or v['distanceMm']!=ref[k]['nearestMm']:
            raise ValueError('Changed selection')
    for k in ('10','25'):
        selected['minDistance'+k] = min(options,key=lambda v:(nearest(v[k]),nearest(v)))
        selected['minGap'+k] = min(options,key=lambda v:(lightest(v[k]),lightest(v)))
    return dict(sources=before,corners=len(signs),choices=len(options),selected=selected)

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
