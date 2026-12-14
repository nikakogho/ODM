"""Necessary clearance conditions for continuously translated mirrored pairs."""
from hashlib import sha256
from itertools import permutations
import json
from math import floor,fsum
import numpy as np
from scripts import lateral_maps as maps,divided_report as prior

search = prior.search
ROOT = maps.ROOT


def load(folder,between=True,meshes=(28,56)):
    info = json.loads((folder/'metadata.json').read_bytes())
    step = info['step']
    if (info['sources']!=maps.hashes() or info['frames']!=662 or info['selection']!=17 or info['between']!=7248
        or step not in (1,2,5)):
        raise ValueError('Wrong inputs')
    grid = np.zeros(tuple(d//step for d in maps.LENGTHS),dtype=np.uint8)
    keys = ['sample','selection']+(['between'] if between else [])
    for n in (f'{i}-{k}' for i in meshes for k in keys):
        raw = (folder/(n+'.bin')).read_bytes()
        if sha256(raw).hexdigest()!=info['maps'][n]:
            raise ValueError('Grid changed')
        grid |= np.frombuffer(raw,dtype=np.uint8).reshape(grid.shape)
    return grid,info


def integrals(grid):
    result = np.pad(grid,((1,0),)*3).astype(np.int32)
    for axis in (2,1,0):
        result.cumsum(axis=axis,out=result)
    return result


def possible(prefix,dims,step,free):
    """Return an outer bound on clear placements for one orientation.

    A lower face in cell i leaves cells [i+1, i+floor(size/step))
    strictly inside the box for any offset in that cell. For centred x
    the lower edge is fixed at zero and cell zero is usable too.
    """
    lengths = tuple((n-1)*step for n in prefix.shape)
    if any(w>l for w,l in zip(dims,lengths,strict=True)):
        return
    widths = [floor(w/step) for w in dims]
    first = [int(free),1,1]
    starts = [floor((l-w)/step)+1 for l,w in zip(lengths,dims,strict=True)]
    if not free:
        starts[0] = 1
    first_x,last_x = starts[0],-1
    if any(k<=i for k,i in zip(widths,first,strict=True)):
        clear = np.ones(starts[1:],dtype=bool)
        first_x,last_x = 0,starts[0]-1
    else:
        # Avoid allocating a full placement tensor at the finest step.
        h,d = starts[1:]
        a,b,c = widths
        clear = np.zeros((h,d),dtype=bool)
        for i in range(starts[0]):
            yz = prefix[i+a]-prefix[i+first[0]]
            hits = yz[b:b+h,c:c+d]-yz[1:1+h,c:c+d]-yz[b:b+h,1:1+d]+yz[1:1+h,1:1+d]
            clear |= hits==0
            if np.any(hits==0):
                first_x,last_x=min(i,first_x),i
    heights = step*np.arange(starts[1])-150
    depths = step*np.arange(starts[2])+350-lengths[2]
    js = np.flatnonzero(clear.any(axis=0))
    if js.size:
        ys = heights[clear.any(axis=1)]
        yield dict(x=[first_x*step,min(lengths[0]-dims[0],(last_x+1)*step)] if free else [0,0],side='front',
                   y=[float(ys.min()+dims[1]/2),float(min(420-dims[1]/2,ys.max()+step+dims[1]/2))],
                   z=[float(depths[js.min()]+dims[2]/2),float(min(350-dims[2]/2,depths[js.max()]+step+dims[2]/2))])


def envelope(grid,step,split=True,half=210,depth=140):
    if not 0<half<=310 or not 100<=depth<350 or half%step or depth%step:
        raise ValueError("Outside map")
    grid = grid[:half//step,:,(depth-100)//step:]
    prefix = integrals(grid)
    rows = []
    for item in search.inventory():
        pair = len(item['indices'])==2
        boxes = []
        for x,y,z in sorted(set(permutations(item['dims']))):
            width = x if pair else x/2
            if width<=grid.shape[0]*step and y<=570 and z<=280:
                boxes.append(dict(side='rear',mm=[x,y,z],y=[-150+y/2,420-y/2],z=[-420+z/2,-140-z/2]))
            for box in possible(prefix,(width,y,z),step,pair and split):
                boxes.append(dict(mm=[x,y,z],spanX=width,**box))
        if not boxes:
            raise ValueError('No positions left for group '+str(item['id']))
        bounds = {k:[min(v[k][0] for v in boxes),max(v[k][1] for v in boxes)] for k in ('y','z')}
        rows.append(dict(group=item['id'],kg=item['kg'],front=any(v['side']=='front' for v in boxes),
                         orientations=boxes,**bounds))
    mass = fsum(t['kg'] for t in rows)
    box = {k:[fsum(t['kg']*t[k][i] for t in rows)/mass for i in range(2)] for k in ('y','z')}
    return dict(kg=mass,groups=rows,**box)
