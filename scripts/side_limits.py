"""Group quarter-mm translation cells by the price points they necessarily cover."""
from unittest.mock import patch
import numpy as np
from scipy.ndimage import minimum_filter1d
from scripts import side_cells as cells

old = cells.prior
PLANE = -148.
BASE = old.fixed


def fixed(items,j):
    remaining = round(24-sum(v['kg'][j] for v in items),8)
    extent = max(v['centre'][2]+v['mm'][2]/2 for v in items if v['key'] not in cells.GROUPS)
    if extent!=cells.FRONT:
        raise ValueError('Front changed')
    return BASE(items,j)-remaining*(350-extent)


def window(a,n,axis):
    # Forward window over n consecutive half-open cells.
    filtered = minimum_filter1d(a,n,axis=axis,origin=-(n//2))
    return filtered[:a.shape[0]-n+1] if axis==0 else filtered[:,:a.shape[1]-n+1]


def ranges(points,lo,hi):
    # An interior point is charged only if it lies inside every translate.
    start = np.searchsorted(points,lo,side='right')
    end = np.searchsorted(points,hi,side='left')
    groups = np.r_[0,np.flatnonzero((start[1:]!=start[:-1])|(end[1:]!=end[:-1]))+1]
    return groups,start[groups],end[groups]


def reduced(grid,bins,mm,pair):
    x,y,z = mm
    w = x if pair else x/2
    # Face positions belong to quarter-mm cells. The cell containing the
    # lower face may be empty. The next floor(4*size)-1 cells are interior.
    nx,ny = int(4*(310-w))+1 if pair else 1,int(4*(570-y))+1
    left = np.arange(nx)/4
    bottom = np.arange(ny)/4-150
    right = left+w
    top = bottom+y
    max_x = np.minimum(left+.25,310-w) if pair else left
    max_y = np.minimum(bottom+.25,420-y)
    inner = window(grid[1:,int(pair):],int(4*y)-1,0)
    depth = window(inner,int(4*w)-int(pair),1)[:ny,:nx]
    # Earlier independent bounds apply first. Each surviving box has its
    # back behind -150. A point in front of -149.99 in the common footprint
    # therefore caps its front face. Retain the earlier gaps and exclusions.
    cap = bins[np.arange(nx)//4][:,np.arange(ny)//4].T+1+z
    if cap.max()-z> -150 or depth.shape!=cap.shape:
        raise ValueError('Plane not established')
    plane = PLANE
    face = np.minimum(depth/100,cap)
    scores = face-z/2+old.SLOPE*(max_y[:,None]+y/2)
    free = np.max(scores-np.maximum(face-plane,0))
    # Identical cuts give identical penalties, so retain only the largest
    # score in each block of x and y indices.
    i,x0,x1 = ranges(old.X,max_x,right)
    k,y0,y1 = ranges(old.Y,max_y,top)
    best = np.maximum.reduceat(np.maximum.reduceat(scores,k,axis=0),i,axis=1)
    return free,best,x0,y0,x1,y1


def aggregate(grid,data):
    result = {}
    for key,opts in data.items():
        packets = [reduced(grid,v,mm,key!='power') for mm,v in opts.items()]
        lower = max(r[0] for r in packets)
        tiles = {}
        for _,best,x0,y0,x1,y1 in packets:
            for k,i in zip(*np.where(best>lower)):
                cuts = tuple(map(int,(x0[i],y0[k],x1[i],y1[k])))
                tiles[cuts] = max(tiles.get(cuts,lower),best[k,i])
        result[key] = dict(free=float(lower),tiles=[[*k,float(v)] for k,v in sorted(tiles.items())])
    return result


def tables(data,margin,j):
    for key in cells.GROUPS:
        kg = sum(v['kg'][j] for v in old.search.reference() if v['key']==key)
        entry = data[key]
        tiles = np.asarray(entry['tiles']).reshape(-1,5)
        yield key,entry['free']*kg,tiles[:,4]*kg,tiles[:,:4].astype(int).T


def calculate(data,margin,j,points=None):
    with patch.object(old,'tables',tables),patch.object(old,'fixed',fixed):
        if points is not None:
            return old.certify(data,margin,j,points)
        return old.optimize(data,margin,j)
