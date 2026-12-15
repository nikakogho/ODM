"""Exact certificates for a fractional, fixed-centre storage comparison."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from math import lcm, prod
from pathlib import Path
import warnings

ROOT = Path(__file__).resolve().parents[1]
MAP = 'project/nine-lower-map.json'
STOCK = 'project/nine-stock-scope.json'
OUTPUT = 'project/nine-lower-capacity.json'


def read(name):
    return json.loads((ROOT/name).read_bytes())


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def sources():
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (MAP,STOCK,'scripts/nine_lower_capacity.py')}


def free_points(dims,blocked):
    """Twice the offset in cells from the middle of the field."""
    require(len(dims)==3 and all(type(n) is int and n>0 for n in dims),'Bad field')
    count = prod(dims)
    require(all(type(i) is int and 0<=i<count for i in blocked),'Bad cell')
    nx,ny,nz = dims
    for i in range(count):
        if i not in blocked:
            j,x = divmod(i,nx)
            z,y = divmod(j,ny)
            yield i,(2*x+1-nx,2*y+1-ny,2*z+1-nz)


def check(dims,blocked,record):
    """Verify the primal witness and independent dual ceiling with integers."""
    occupied = int(record['fullHex'],16)
    require(0<=occupied and occupied.bit_length()<=prod(dims),'Outside field')
    partial = {i:Fraction(n,d) for i,n,d in record['partial']}
    require(len(partial)==len(record['partial']) and all(0<v<1 for v in partial.values()),
            'Invalid fraction')
    dual = [Fraction(n,d) for n,d in record['dual']]
    require(len(dual)==3,'Wrong dual dimension')
    scale = lcm(*(v.denominator for v in [*dual,*partial.values()]))
    a,b,c = (int(v*scale) for v in dual)
    mass = upper = mx = my = mz = 0
    for i,(x,y,z) in free_points(dims,blocked):
        upper += max(0,scale-a*x-b*y-c*z)
        if occupied>>i & 1:
            occupied ^= 1<<i
            weight = scale
        elif i in partial:
            weight = int(partial.pop(i)*scale)
        else:
            continue
        mass += weight
        mx += weight*x
        my += weight*y
        mz += weight*z
    require(not occupied and not partial,'Occupied blocked or repeated cells')
    require(mx==my==mz==0,'Nonzero moment')
    require(upper==mass and Fraction(mass,scale)==Fraction(*record['cells']),
            'Upper and lower certificates differ')
    return Fraction(mass,scale)


def solve(dims,blocked):
    """A floating basis proposes the solution. Only an exact match is accepted."""
    import numpy as np
    from scipy.optimize import linprog, OptimizeWarning
    points = dict(free_points(dims,blocked))
    full,partial,dual = 0,[],[Fraction(0)]*3
    if points:
        coords = np.asarray(list(points.values()),dtype=float)
        # The largest absolute 3x3 minor bounds the denominators of a basic
        # solution by Cramer's rule. Smaller minors include slack columns.
        cap = 6*prod(max(1,n-1) for n in dims)
        def exact(x):
            return Fraction(float(x)).limit_denominator(cap)
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message='Unrecognized options detected.*threads',
                                    category=OptimizeWarning)
            result = linprog(-np.ones(len(points)),A_eq=coords.T,b_eq=np.zeros(3),
                             bounds=(0,1),method='highs-ds',options={'threads':1})
        require(result.success,result.message)
        dual = [exact(-v) for v in result.eqlin.marginals]
        for i,v in zip(points,result.x,strict=True):
            if v==0:
                continue
            value = exact(v)
            if value==1:
                full |= 1<<i
            elif value:
                partial.append([i,value.numerator,value.denominator])
    total = full.bit_count()+sum((Fraction(n,d) for _,n,d in partial),Fraction())
    def sides(axis):
        negative = sum(v[axis]<0 for v in points.values())
        positive = sum(v[axis]>0 for v in points.values())
        return [negative,len(points)-negative-positive,positive]
    by_axis = [sides(j) for j in range(3)]
    bounds = [[min(v),max(v)] for v in zip(*points.values())]
    record = dict(freeCells=len(points),freeBySide=by_axis[0],freeByAxis=by_axis,
                  halfStepRanges=bounds,fullHex=format(full,'x'),partial=partial,
                  dual=[[v.numerator,v.denominator] for v in dual],
                  cells=[total.numerator,total.denominator])
    check(dims,blocked,record)
    return record


def report():
    pin = sources()
    field,stock = read(MAP),read(STOCK)
    dims = field['dims']
    require(dims==[48,24,24] and field['offsets']==[-n//2 for n in dims]
            and field['originMm']==[0,-293.964,-18.261] and field['poses']==734,'Changed frame')
    masks = ('guarded','surface','openTube')
    shapes = ('short','middle','tall','common')
    source = {(r['shape'],r['mask']):r for r in field['rows']}
    require(len(source)==len(field['rows'])==12,'Missing or repeated map')
    targets = [r for r in stock['rows'] if r['carriedM'] in (10,32,50)]
    require([r['carriedM'] for r in targets]==[10,32,50] and len(stock['basis'])==4,
            'Missing stock controls')
    rows = []
    unit = field['stepMm']**3/1e6
    union = {k:set() for k in masks}
    for shape in shapes:
        previous = set(range(prod(dims)))
        lower = 0
        for key in masks:
            ref = source[shape,key]
            bits = int(ref['blockedHex'],16)
            require(bits>=0 and bits.bit_length()<=prod(dims),'Mask outside field')
            blocked = {i for i in range(prod(dims)) if bits>>i&1}
            require(blocked<=previous,'Incorrect mask ordering')
            previous = blocked
            if shape=='common':
                require(union[key]==blocked,'Incorrect shared cells')
            else:
                union[key].update(blocked)
            r = solve(dims,blocked)
            size = Fraction(*r['cells'])
            require(r['freeCells']==ref['freeCells'] and
                    max(lower,ref['reflected']['cells'])<=size<=r['freeCells'],'Lost control')
            lower = size
            litres = float(size)*unit
            comparisons = []
            for t in targets:
                sampled = [v<=litres for v in t['sampledL']]
                bounded = [v<=litres for v in t['boundedL']]
                comparisons.append(dict(carriedM=t['carriedM'],sampled=sampled,bounded=bounded,
                                        labelsWithin=sum(sampled[1:])))
            rows.append(dict(shape=shape,mask=key,**r,litres=litres,
                             uncentredL=r['freeCells']*unit,comparisons=comparisons))
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,dims=dims,stepMm=field['stepMm'],originMm=field['originMm'],
                poses=field['poses'],basis=stock['basis'],rows=rows,
                scope='Independent fractional cell weights with fixed cell centres and exact zero '
                      'first moments relative to the rounded grid origin. No connectivity constraint.',
                installedCapacity=None,continuousClearance=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
