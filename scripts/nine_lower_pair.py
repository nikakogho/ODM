"""Allow different shapes on opposite sides of the lower motion reference."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELD = 'project/nine-lower-map.json'
DEMAND = 'project/nine-stock-scope.json'
OUTPUT = 'project/nine-lower-pair.json'


def read(k):
    return json.loads((ROOT/k).read_bytes())


def sources():
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (FIELD,DEMAND,'scripts/nine_lower_pair.py')}


def solve(dims,blocked):
    """Maximise the smaller capacity with equal mass and opposite centres."""
    nx,ny,nz = dims
    if not all(type(d) is int and d>0 for d in dims) or nx%2:
        raise ValueError('Expected an even width')
    rows = [[0]*ny for _ in range(nz)]
    for n in blocked:
        if type(n) is not int or not 0<=n<prod(dims):
            raise ValueError('Invalid index')
        rows[n//(ny*nx)][n//nx%ny] |= 1<<(n%nx)
    # Store best volume and integer boundaries by doubled centre.
    sides = [{},{}]
    full = (1<<nx)-1
    for z0 in range(nz):
        through = [0]*ny
        for z1 in range(z0+1,nz+1):
            through = [a|b for a,b in zip(through,rows[z1-1],strict=True)]
            for y0 in range(ny):
                mask = 0
                for y1 in range(y0+1,ny+1):
                    mask |= through[y1-1]
                    if mask==full:
                        break
                    area = (y1-y0)*(z1-z0)
                    for side,record in enumerate(sides):
                        start = side*(nx//2)
                        stop = start+nx//2
                        clear = (~mask)&((1<<stop)-(1<<start))
                        while clear:
                            # For this y-z footprint, slide the doubled x centre
                            # along each clear run. The widest box touches an end.
                            lo = (clear & -clear).bit_length()-1
                            bar = clear+(1<<lo)
                            hi = (bar & -bar).bit_length()-1
                            clear &= bar
                            for cx in range(2*lo+1,2*hi):
                                width = min(cx-2*lo,2*hi-cx)
                                cells = width*area
                                key = (cx,y0+y1,z0+z1)
                                if cells>record.get(key,(0,))[0]:
                                    record[key] = (cells,[(cx-width)//2,y0,z0],[(cx+width)//2,y1,z1])
    best = (0,0)
    boxes = []
    for centre,left in sides[0].items():
        right = sides[1].get(tuple(2*d-c for d,c in zip(dims,centre,strict=True)))
        if right is None:
            continue
        rank = (min(left[0],right[0]),left[0]+right[0])
        if rank>best:
            best = rank
            boxes = [dict(cells=n,lo=a,hi=b) for n,a,b in (left,right)]
    return dict(sideCells=best[0],boxes=boxes)


def report():
    pin = sources()
    grid = read(FIELD)
    demand = read(DEMAND)
    dims,step = grid['dims'],grid['stepMm']
    if dims!=[48,24,24] or grid['offsets']!=[-24,-12,-12]:
        raise ValueError('Changed field')
    rows = []
    for r in grid['rows']:
        blocked = int(r['blockedHex'],16)
        if blocked.bit_length()>prod(dims):
            raise ValueError('Out of bounds')
        answer = solve(dims,{i for i in range(prod(dims)) if blocked>>i & 1})
        total = 2*answer['sideCells']
        if not r['reflected']['cells']<=total<=r['independent']['cells']:
            raise ValueError('Lost symmetric control or exceeded independent upper bound')
        litres = total*step**3/1e6
        limits = [dict(carriedM=q['carriedM'],ideal=q['sampledL'][0]<=litres,
                       labels=sum(v<=litres for v in q['sampledL'][1:])) for q in demand['rows']]
        rows.append(dict(shape=r['shape'],mask=r['mask'],balancedL=litres,
                         reflectedL=r['reflected']['litres'],sampled=limits,**answer))
    if pin!=sources():
        raise ValueError('Input changed')
    return dict(sources=pin,dims=dims,stepMm=step,rows=rows,physicalFit=None,loadedMotion=None,
                scope='Equal masses centred in separate whole-cell boxes on the 3D grid. '
                      'Capacity is twice the smaller volume. Additional mass, inertia, shape and enclosure unknown.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,indent=2)
        stream.write('\n')
