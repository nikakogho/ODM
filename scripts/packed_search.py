"""Optimise the short shape's upper mass score on the archived rear surface grid."""
from copy import deepcopy
from hashlib import sha256
from unittest.mock import patch

import numpy as np
from scripts import adjust_registration as reg

study,comparison,ROOT = reg.study,reg.comparison,reg.ROOT
bound,search = study.rear.bound,study.search
SLOPE = .06185
X,Y = np.arange(.25,310,5),np.arange(-149.75,420,5)
MARGIN = 1


def hashes():
    return {**reg.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/packed_search.py',reg.OUTPUT)}}


def grid():
    data = study.maps.layout.read(study.OUTPUT)
    if data['sources']!=study.hashes() or data['margin']!=MARGIN:
        raise ValueError('Stale surface')
    return study.archive.decode(data['surfaces']['short'])


def fixed(items,j):
    y,z = comparison.assumptions(items)['front']
    rest = 24-sum(v['kg'][j] for v in items)
    return sum(v['kg'][j]*(v['centre'][2]+SLOPE*v['centre'][1]) for v in items
               if v['key'] not in search.KEYS)+rest*(z+SLOPE*y)


def score(items,j):
    return (fixed(items,j)+sum(v['kg'][j]*(v['centre'][2]+SLOPE*v['centre'][1])
                               for v in items if v['key'] in search.KEYS))/24


def certificate(surface,j,points=None):
    with patch.object(bound,'SLOPE',SLOPE),patch.object(bound,'fixed',fixed), \
            patch.object(bound,'X',X),patch.object(bound,'Y',Y):
        if points is None:
            return bound.optimize(surface,MARGIN,j)
        return bound.certify(surface,MARGIN,j,points)


def reduce_pairs(surface,j,cert,incumbent):
    prices = np.zeros((len(X),len(Y)))
    for i,k,value in cert['points']:
        prices[i,k] = value
    # Even if all other groups earn their independent maxima, this one
    # cannot give up more than the full gap to a known feasible score.
    loss = 24*(cert['upper']-incumbent)
    if loss<0:
        raise ValueError('Upper bound below incumbent')
    groups = {}
    checks = {}
    for key in search.KEYS:
        boxes = [v for v in search.reference() if v['key']==key]
        v = search.options(surface,boxes,MARGIN)
        kg = sum(x['kg'][j] for x in boxes)
        top = kg*.5*(v[:,2]+v[:,5]+SLOPE*(v[:,1]+v[:,4]))
        if key=='power':
            # Relax every conflict with this group, then check that its
            # independent best placement actually fits the winning triple.
            i = int(np.argmax(top))
            groups[key] = v[i],float(top[i])
            continue
        cutoff = cert['groups'][key]-loss
        free = float((top-kg*np.maximum(v[:,5]-bound.PLANE,0)).max())
        if v[:,2].max()>=bound.PLANE or free>=cutoff:
            raise ValueError('Cannot force intersection with common plane')
        cuts = np.stack([np.searchsorted(axis,v[:,k],side='right' if k<2 else 'left')
                         for axis,k in ((X,0),(Y,1),(X,3),(Y,4))])
        charged = bound.scores((key,free,top,cuts),prices)
        idx = np.argsort(-top,kind='stable')
        idx = idx[charged[idx]>=cutoff]
        groups[key] = v[idx],top[idx]
        checks[key] = dict(initial=len(v),remaining=len(idx),free=free,cutoff=cutoff)
    return groups,checks


def compatible(v,w):
    """For each v, bit k marks a w[k] that can share the depth plane."""
    rows = []
    gap = 2*MARGIN
    for block in np.array_split(v,len(v)//100+1):
        ok = ((block[:,3,None]+gap<=w[:,0])|(block[:,4,None]+gap<=w[:,1])|
              (block[:,0,None]>=w[:,3]+gap)|(block[:,1,None]>=w[:,4]+gap))
        rows.extend(int.from_bytes(t.tobytes(),'little') for t in np.packbits(ok,axis=1,bitorder='little'))
    return rows


def first(bits):
    return (bits & -bits).bit_length()-1


def triple(gear,limiter,brake):
    # Each group is in decreasing raw score order. Hence only the first
    # compatible brake can improve the bound for a given gear and limiter.
    (v,vs),(w,ws),(u,us) = gear,limiter,brake
    vw,vu,wu = compatible(v,w),compatible(v,u),compatible(w,u)
    best = -np.inf
    chosen = None
    for i in range(len(v)):
        if vs[i]+ws[0]+us[0]<=best:
            break
        bits = vw[i]
        while bits:
            j = first(bits)
            if vs[i]+ws[j]+us[0]<=best:
                break
            possible = vu[i]&wu[j]
            if possible:
                k = first(possible)
                value = vs[i]+ws[j]+us[k]
                if value>best:
                    best,chosen = value,(v[i],w[j],u[k])
            bits &= bits-1
    if chosen is None:
        raise ValueError('No compatible triple')
    return chosen,float(best)


def solve(surface,j,points=None):
    earlier = study.maps.layout.read(study.OUTPUT)['settings'][0]['items']
    incumbent = score(earlier,j)
    cert = certificate(surface,j,points)
    groups,checks = reduce_pairs(surface,j,cert,incumbent)
    keys = ('gear','limiter','brake')
    chosen,total = triple(*(groups[k] for k in keys))
    items = deepcopy(search.reference())
    for key,pos in zip(keys,chosen,strict=True):
        search.set_box(items,key,pos)
    power,value = groups['power']
    search.set_box(items,'power',power)
    study.move(items,{})
    best = score(items,j)
    if (abs(best-(fixed(items,j)+value+total)/24)>1e-8 or best<incumbent or
            any(study.allowance(surface,items).values())):
        raise ValueError('Unattained bound')
    return dict(items=items,incumbent=incumbent,best=best,certificate=cert,checks=checks)
