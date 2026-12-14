"""Try positions behind the full moving surfaces, preserving the four clear front volumes."""
from copy import deepcopy
from itertools import permutations
import numpy as np
from scripts import rear_maps as maps

ex = maps.ex
KEYS = ('gear','limiter','brake','power')


def reference():
    row = maps.layout.read(maps.base.OUTPUT)['cases'][2]
    if row['poses']['overlap'] or row['motion']['overlap'] or row['gap']!=1.5:
        raise ValueError('Changed reference')
    return row['items']


def windows(grid,h,w):
    vertical = np.lib.stride_tricks.sliding_window_view(grid,h,axis=0).min(axis=2)
    return np.lib.stride_tricks.sliding_window_view(vertical,w,axis=1).min(axis=2)


def options(grid,group,margin):
    # [minX,minY,minZ,maxX,maxY,maxZ] in the positive lateral half.
    # The centred battery spans x=0. Width and depth are unrounded.
    paired = len(group)==2
    rows = []
    for x,y,z in sorted(set(permutations(group[0]['mm']))):
        w = x if paired else x/2
        nx,ny = int(np.ceil((w+(2*margin if paired else margin))/2)),int(np.ceil((y+2*margin)/2))
        bounds = windows(grid,ny,nx)
        if not paired:
            bounds = bounds[:,:1]
        a,b = np.where(bounds-z-margin>=-420)
        high = bounds[a,b].astype(float)-margin
        left = 2*b+(nx-w/2 if paired else 0.)
        bottom = 2*a-150+ny-y/2
        rows.append(np.column_stack((left,bottom,high-z,left+w,bottom+y,high)))
    return np.vstack(rows)


def eligible(options,placed,gap):
    result = options.copy()
    for prior in placed:
        overlap = ((result[:,0]<prior[3]+gap)&(result[:,3]>prior[0]-gap)&
                   (result[:,1]<prior[4]+gap)&(result[:,4]>prior[1]-gap))
        # A previously placed group takes priority. Push the later one
        # behind it wherever their projections overlap.
        shift = np.where(overlap,np.maximum(result[:,5]-prior[2]+gap,0),0)
        result[:,2] -= shift
        result[:,5] -= shift
    return result[result[:,2]>=-420]


def set_box(items,key,pos):
    for v in items:
        if v['key']==key:
            centre = (pos[:3]+pos[3:])/2
            mm = pos[3:]-pos[:3]
            if key=='power':
                centre[0] = 0
                mm[0] *= 2
            elif v['centre'][0]<0:
                centre[0] *= -1
            if sorted(mm.tolist())!=sorted(v['mm']):
                raise ValueError('Volume resized')
            v.update(centre=centre.tolist(),mm=mm.tolist())


def greedy(grid,margin,slope=0.):
    base = reference()
    menu = {k:options(grid,[v for v in base if v['key']==k],margin) for k in KEYS}
    best = {k:float(np.max((v[:,2]+v[:,5])/2)) for k,v in menu.items()}
    runs = []
    for order in permutations(KEYS):
        chosen = {}
        for k in order:
            v = eligible(menu[k],chosen.values(),2*margin)
            z = v[:,2]+v[:,5]+slope*(v[:,1]+v[:,4])
            top = v[z==z.max()]
            i = np.argmin(abs(top[:,1]+top[:,4]-560))
            chosen[k] = top[i]
        items = deepcopy(base)
        for key,pos in chosen.items():
            set_box(items,key,pos)
        props = [ex.cargo.properties(items,i) for i in (0,1)]
        runs.append(dict(order=list(order),margin=margin,slope=slope,items=items,properties=props))
    def score(v):
        p = v['properties'][1]
        return p['bestMm']+slope*p['centreMm'][1]*p['placedKg']/24
    return best,max(runs,key=score)
