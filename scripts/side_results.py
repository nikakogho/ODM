"""Rebuild the shared-layout bounds and publish only aggregate proof inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts import side_limits as limits, side_samples as samples, side_depth as depth

cells,old = limits.cells,limits.old
ROOT = cells.ROOT
OUTPUT = 'project/side-results.json'
PROOF = 'project/side-proof.json'


def hashes():
    return {**depth.hashes(),**samples.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/side_limits.py','scripts/side_results.py')}}


def solve(grid,coarse,margin):
    # Optimise on a regular grid, then recheck with only the axes carrying
    # nonzero prices. Any set of nonnegative prices gives a valid upper bound.
    with patch.object(old,'X',np.arange(.25,310,5)),patch.object(old,'Y',np.arange(-149.75,420,5)):
        groups = limits.aggregate(grid,coarse)
        prices = [limits.calculate(groups,margin,j)['points'] for j in (0,1)]
        ix = sorted({i for row in prices for i,_,_ in row})
        iy = sorted({k for row in prices for _,k,_ in row})
        x,y = old.X[ix],old.Y[iy]
    checks = []
    with patch.object(old,'X',x),patch.object(old,'Y',y):
        groups = limits.aggregate(grid,coarse)
        for j,row in enumerate(prices):
            points = [[ix.index(i),iy.index(k),v] for i,k,v in row]
            checks.append(limits.calculate(groups,margin,j,points))
    return dict(marginMm=margin,x=x.tolist(),y=y.tolist(),groups=groups),checks


def report(folders,interior,fine,proof,output):
    before = hashes()
    history = cells.space.layout.read(cells.history.OUTPUT)
    if history['sources']!=cells.history.hashes() or history['slope']!=old.SLOPE:
        raise ValueError('Changed pitch inputs')
    needed = cells.history.required(history['floors'])
    grid = depth.read(fine)
    mask,files = samples.load(interior,cells.load(folders))
    rows,archive = [],[]
    for margin in (0,1):
        data,checks = solve(grid,cells.collect(mask,margin),margin)
        archive.append(data)
        for j,check in enumerate(checks):
            placed = round(sum(v['kg'][j] for v in old.search.reference()),8)
            rows.append(dict(marginMm=margin,placedKg=placed,unassignedKg=round(24-placed,8),
                             shortfallMm=round(needed-check['upper'],8),**check))
            print(margin,placed,check['upper'],flush=True)
    if hashes()!=before:
        raise ValueError('Inputs changed')
    with proof.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(archive,separators=(',',':'),allow_nan=False),file=stream)
    result = dict(sources=before,samples=files,depthDigest=sha256(grid).hexdigest(),
                  proofDigest=sha256(proof.read_bytes()).hexdigest(),frontMm=cells.FRONT,
                  slope=old.SLOPE,planeMm=limits.PLANE,needed=needed,rows=rows)
    with output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folders',nargs=3,type=Path,required=True)
    for name in ('interior','fine','proof','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    report(**vars(parser.parse_args()))
