"""Test simultaneous placements of the motor pair and both smaller electrical estimates."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import front_proof as proof, front_share as share, cargo_results as cargo

ROOT,layout = proof.ROOT,proof.layout
OUTPUT = 'project/front-examples.json'
BASE = 'project/cargo-results.json'


def sources():
    return {**proof.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (BASE,layout.OUTPUT,proof.OUTPUT,'scripts/front_examples.py','scripts/front_share.py',
                      'scripts/cargo_results.py')}}


def surviving():
    raw = layout.read(proof.OUTPUT)
    if raw['sources']!=proof.sources():
        raise ValueError('Mismatched sources')
    groups = [proof.survivors(row,raw['triangles']) for row in raw['groups']]
    if list(map(len,groups))!=raw['counts']:
        raise ValueError('Clipping and separating axes disagree')
    if any(v['low'][2]+v['mm'][2]/2<=0 for cells in groups for v in cells):
        raise ValueError('Remaining side placements must be split out')
    return groups


def erosion(cells,dims):
    # Use only cells away from the edge of the remaining intervals to
    # choose examples. Distance here is a search heuristic, never clearance.
    pts = np.array([v['low'] for v in cells if v['mm']==dims],dtype=int)
    if not len(pts):
        raise ValueError('No candidate cells')
    axes = range(3) if cells[0]['pair'] else range(1,3)
    ix = pts[:,axes]-pts[:,axes].min(axis=0)+1
    zone = np.zeros(ix.max(axis=0)+2,dtype=bool)
    zone[tuple(ix.T)] = True
    scores = np.zeros(len(pts),int)
    while zone.any():
        scores += zone[tuple(ix.T)]
        for k in range(zone.ndim):
            zone = zone & np.roll(zone,1,k) & np.roll(zone,-1,k)
    centres = pts+(np.asarray(dims)+1)/2
    if not cells[0]['pair']:
        centres[:,0] = 0
    return centres,scores


def examples(motors,electronics):
    sizes = ([63,100,63],[60,100,100])
    m,ms = erosion(motors,sizes[0])
    e,es = erosion(electronics,sizes[1])
    base = layout.read(layout.OUTPUT)['sampled']['layouts']['rear']['items']
    result = []
    for gap in (1,2,3,4):
        for margin in range(6,0,-1):
            candidates = m[(m[:,0]>=61.5+gap)&(ms>=margin)]
            single = e[es>=margin]
            if not len(candidates) or not len(single):
                continue
            lower = single[single[:,1]<=single[:,1].max()-100-gap]
            if not len(lower):
                continue
            motor = candidates[np.argmax(candidates[:,2])]
            # Scan thresholds between the two centred single boxes.
            pairs = []
            for y in np.unique(lower[:,1]):
                lo = lower[lower[:,1]==y]
                hi = single[single[:,1]>=y+100+gap]
                a,b = sorted([lo[np.argmax(lo[:,2])],hi[np.argmax(hi[:,2])]],key=lambda v:v[2])
                pairs.append((.8*a[2]+1.2*b[2],a,b))
            _,a,b = max(pairs,key=lambda t:t[0])
            items = deepcopy(base)
            for i,v in ((0,motor*[-1,1,1]),(1,motor),(9,a),(10,b)):
                items[i].update(centre=v.tolist(),mm=sizes[int(i>1)])
            result.append(dict(gap=gap,margin=margin,items=items))
            break
    if not result:
        raise ValueError('No simultaneous example')
    return result


def replay(cases):
    _,raw = layout.trials.frame_trials.frames()
    layouts = [c['items'] for c in cases]
    def worker(task):
        p,n,start = task
        batch = None if start<0 else raw[start:start+660]
        keys = [(clip,i) for clip,i,q in batch] if batch else [('poses',i) for i in range(17)]
        frames = [q for _,_,q in batch] if batch else None
        rows = layout.trials.check(dict(id=p,n=n,frames=frames,layouts=layouts,direct=not batch))
        return p,n,keys,rows
    tasks = [(p,n,start) for p in layout.IDS for n in layout.MESH for start in [-1,*range(0,len(raw),660)]]
    records = [{} for c in cases]
    with ThreadPoolExecutor(max_workers=10) as pool:
        for p,n,keys,rows in pool.map(worker,tasks):
            for (clip,i),hits in zip(keys,rows,strict=True):
                for d,row in zip(records,hits,strict=True):
                    d.setdefault((p,clip,i),{})[n] = set(map(tuple,row))
    for d,case in zip(records,cases,strict=True):
        if len(d)!=23781 or any(sorted(q)!=layout.MESH for q in d.values()):
            raise ValueError('Incomplete replay')
        all_hits = {k:set.union(*v.values()) for k,v in d.items()}
        case['poses'],case['motion'] = [layout.trials.summary({k:v for k,v in all_hits.items()
                                        if (k[1]=='poses')==poses}) for poses in (True,False)]
        case['perMesh'] = [sum(bool(v[n]) for v in d.values()) for n in layout.MESH]
        print(case['gap'],case['margin'],case['poses']['overlap'],case['motion']['overlap'],flush=True)


def report():
    before = sources()
    groups = surviving()
    upper = share.solve(*groups,*proof.scan.FLOORS)
    cases = examples(*groups)
    replay(cases)
    old = layout.read(BASE)
    for case in cases:
        case['properties'] = [cargo.properties(case['items'],i) for i in (0,1)]
        for r in case['properties']:
            r['excluded'] = sum(r['bestMm']<x['minDepthMm'] for x in old['limits'])
    if before!=sources():
        raise ValueError('Changed sources')
    return dict(sources=before,upper=upper,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
