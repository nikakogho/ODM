"""Bound continuous box placements by pairing their mandatory integer cores."""
import argparse
from hashlib import sha256
import itertools
import json
from math import prod

from scripts import nine_lower_pair as pair

ROOT,read = pair.ROOT,pair.read
OUTPUT = 'project/nine-lower-limit.json'


def sources():
    return pair.sources() | {k:sha256((ROOT/k).read_bytes()).hexdigest()
                             for k in (pair.OUTPUT,'scripts/nine_lower_limit.py')}


def bound(dims,blocked):
    nx,ny,nz = dims
    if nx%2 or not all(type(n) is int and n>0 for n in dims):
        raise ValueError('Expected positive integer grid with even width')
    half = nx//2
    size = (half,ny,nz)
    # A missing whole interval on any axis implies width below two cells.
    thin = max(min(n,2)*prod(size)//n for n in size)
    width = (1<<half)-1
    left,right = ([[width]*ny for _ in range(nz)] for _ in range(2))
    for i in blocked:
        if type(i) is not int or not 0<=i<prod(dims):
            raise ValueError('Invalid index')
        z,t = divmod(i,nx*ny)
        y,x = divmod(t,nx)
        if x>=half:
            right[nz-1-z][ny-1-y] &= ~(1<<(nx-1-x))
        else:
            left[z][y] &= ~(1<<x)

    def thick(rows):
        # Any pair improving the thin bound must have a nonempty
        # whole-cell core on both sides. Keep every competitive core centre.
        best = {}
        def span(a,b,n):
            return min(n,b+1)-max(0,a-1)
        for z0 in range(nz):
            across = [width]*ny
            for z1 in range(z0+1,nz+1):
                across = [a&b for a,b in zip(across,rows[z1-1],strict=True)]
                depth = span(z0,z1,nz)
                for y0 in range(ny):
                    mask = width
                    for y1 in range(y0+1,ny+1):
                        mask &= across[y1-1]
                        if not mask:
                            break
                        area = depth*span(y0,y1,ny)
                        if area*half<=thin:
                            continue
                        bits = mask
                        while bits:
                            start = (bits&-bits).bit_length()-1
                            endbit = bits+(1<<start)
                            stop = (endbit&-endbit).bit_length()-1
                            bits &= endbit
                            if span(start,stop,half)*area<=thin:
                                continue
                            for cx in range(2*start+1,2*stop):
                                # At fixed core centre the widest available
                                # interval contains every narrower one.
                                a = max(start,cx-stop)
                                capacity = span(a,cx-a,half)*area
                                if capacity>thin:
                                    k = cx,y0+y1,z0+z1
                                    best[k] = max(best.get(k,0),capacity)
        return best

    first,second = thick(left),thick(right)
    maximum = thin
    for (x,y,z),cells in first.items():
        if cells<=maximum:
            continue
        # Reflection makes the two true centres coincide. Each integer
        # doubled centre differs by strictly less than one from that target.
        for a,b,c in itertools.product((-1,0,1),repeat=3):
            limit = min(cells,second.get((x+a,y+b,z+c),0))
            maximum = max(maximum,limit)
    return maximum


def report():
    pin = sources()
    prior = read(pair.OUTPUT)
    if prior['sources']!=pair.sources():
        raise ValueError('Unmatched control')
    data = read(pair.FIELD)
    dims,step = data['dims'],data['stepMm']
    demand, = [v for v in read(pair.DEMAND)['rows'] if v['carriedM']==32]
    rows = []
    for r in data['rows']:
        if r['mask']!='openTube':
            continue
        bits = int(r['blockedHex'],16)
        count = bound(dims,{i for i in range(prod(dims)) if bits>>i&1})
        control, = [v for v in prior['rows'] if v['shape']==r['shape'] and v['mask']==r['mask']]
        litres = count*2*step**3/1e6
        if count<control['sideCells']:
            raise ValueError('Bound below integer witness')
        rows.append(dict(shape=r['shape'],sideMaxCells=count,combinedMaxL=litres,
                         excluded32=sum(n>litres for n in demand['sampledL'][1:])))
    if pin!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=pin,dims=dims,stepMm=step,rows=rows,minimumLabel32L=min(demand['sampledL'][1:]),
                attainableVolume=None,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=pair.Path)
    result = report()
    with parser.parse_args().output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
