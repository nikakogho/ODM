"""Continuous translation intervals for seven rear volumes, including pockets beside the body."""
from itertools import permutations
from hashlib import sha256
from pathlib import Path
from math import floor
import numpy as np

from scripts import cargo_space as space, rear_results as history

prior = history.bound
ROOT = space.layout.ROOT
GROUPS = prior.search.KEYS
FRONT = 263.5


def hashes():
    return {**history.hashes(),**space.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/side_cells.py',space.OUTPUT,history.OUTPUT)}}


def load(folders):
    grid,maps = space.combined(folders)
    data = space.layout.read(space.OUTPUT)
    if data['sources']!=space.hashes() or data['maps']!=maps:
        raise ValueError('Stale maps')
    return grid


def intervals(prefix,mm,pair):
    # For each transverse cell of lower corners return the last viable
    # depth bin for the rear face. Allow gaps along the full depth of the search.
    x,y,z = mm
    a,b,c = floor(x if pair else x/2),floor(y),floor(z)
    h,d = floor(570-y)+1,floor(770-z)+1
    grid = np.full((floor(310-x)+1 if pair else 1,h),-1000,dtype=np.int16)
    for i in range(len(grid)):
        yz = prefix[i+a]-prefix[i+int(pair)]
        count = yz[b:b+h,c:c+d]-yz[1:1+h,c:c+d]-yz[b:b+h,1:1+d]+yz[1:1+h,1:1+d]
        ok = count==0
        valid = ok.any(axis=1)
        grid[i,valid] = d-1-np.argmax(ok[valid,::-1],axis=1)-420
    return grid


def collect(mask,margin):
    prefix = space.bounds.old.integrals(mask)
    result = {}
    inventory = space.layout.inventory()
    for key in GROUPS:
        group, = [v for v in inventory if v['key']==key]
        options = {}
        for original in sorted(set(permutations(group['mm']))):
            dims = tuple(float(v+2*margin) for v in original)
            options[dims] = intervals(prefix,dims,group['qty']==2)
        result[key] = options
    return result


def save(path,rows):
    with path.open('xb') as out:
        np.savez_compressed(out,**{key+'-'+','.join(map(str,mm)):grid
            for key,options in rows.items() for mm,grid in options.items()})


def read(path):
    result = {k:{} for k in GROUPS}
    with np.load(path,allow_pickle=False) as data:
        for name in data.files:
            key,dims = name.split('-')
            result[key][tuple(map(float,dims.split(',')))] = data[name]
    return result
