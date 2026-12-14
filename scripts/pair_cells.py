"""Remaining translations for the front and side checks."""
from hashlib import sha256
from itertools import permutations
from math import floor
import json
from pathlib import Path
import argparse
import numpy as np

from scripts import flank_report as prior

maps,space = prior.maps,prior.bounds.old
ROOT = maps.ROOT
PLAN = {2:[1.,.95,.90],1:[1.,.95,.90],7:[1.,.95,.90]}


def hashes():
    return {**prior.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/pair_cells.py',prior.OUTPUT)}}


def cells(prefix,dims,pair,cutoff):
    # Keep every 1 mm translation cell that could place its centre beyond
    # the cutoff. The shortened search map starts at z=-200 mm.
    x,y,z = dims
    if z/2-cutoff>=199 or x>310 or y>570:
        raise ValueError('Outside reduced search region')
    a,b,c = floor(x if pair else x/2),floor(y),floor(z)
    h,d = floor(570-y)+1,floor(550-z)+1
    corners = []
    for i in (range(floor(310-x)+1) if pair else [0]):
        yz = prefix[i+a]-prefix[i+int(pair)]
        count = yz[b:b+h,c:c+d]-yz[1:1+h,c:c+d]-yz[b:b+h,1:1+d]+yz[1:1+h,1:1+d]
        count[:,:floor(200+cutoff-z/2)] = 1
        j,k = np.where(count==0)
        corners.extend([i,int(q)-150,int(r)-200] for q,r in zip(j,k,strict=True))
    return corners


def candidates(prefix,item,scale,cutoff=-85):
    pair = len(item['indices'])==2
    options = []
    for dims in sorted(set(permutations(t*scale for t in item['dims']))):
        points = cells(prefix,dims,pair,cutoff)
        options.append(dict(mm=list(dims),cells=points))
    return dict(group=item['id'],scale=scale,cutoff=cutoff,pair=pair,orientations=options)


def report(folder):
    before = hashes()
    grid,info = maps.load(folder,'short')
    base = prior.pitch.m.read(prior.OUTPUT)
    if base['sources']!=prior.hashes() or info['maps']!=base['maps']:
        raise ValueError('Different masks')
    prefix = space.integrals(grid[:,:,220:])
    items = space.search.inventory()
    cases = []
    for key,scales in PLAN.items():
        for scale,name in zip(scales,('wide','five','ten'),strict=True):
            case = candidates(prefix,items[key],scale)
            # The previous unconstrained extrema must reproduce exactly.
            values = [v[2]+1+t['mm'][2]/2 for t in case['orientations'] for v in t['cells']]
            old = base['cases'][name]['groups'][key]['z'][1]
            if bool(values)!=(old>case["cutoff"]) or values and abs(max(values)-old)>1e-6:
                raise ValueError('Changed forward limit')
            case['count'] = len(values)
            cases.append(case)
    # If a smaller battery occupies its front position, its common core
    # must be left free by both centred electronics estimates. Verify
    # containment in all unresolved battery intervals in the reduction.
    del prefix
    core = [[0,66,146],[63,185,230]]
    grid[:63,216:335,566:650] = 1
    prefix = space.integrals(grid[:,:,220:])
    for key in (8,9):
        case = candidates(prefix,items[key],1.,0)
        case['count'] = sum(len(t['cells']) for t in case['orientations'])
        cases.append(case)
    if hashes()!=before:
        raise ValueError('Inputs changed')
    return dict(sources=before,cases=cases,core=core)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8') as file:
        print(json.dumps(result),file=file)
