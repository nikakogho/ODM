"""Can one fixed-size mirrored volume move vertically for different drawings?"""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELD = 'project/nine-band-pair.json'
BASE = 'project/nine-lower-map.json'
LIMITS = 'project/nine-stock-scope.json'
OUTPUT = 'project/nine-band-adjust.json'


def read(k):
    return json.loads((ROOT/k).read_bytes())


def sources():
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (FIELD,BASE,LIMITS,'scripts/nine_band_adjust.py')}


def solve(dims,masks):
    nx,ny,nz = dims
    if nx%2 or not all(type(n) is int and n>0 for n in dims) or not masks:
        raise ValueError('Expected nonempty drawings with even field width')
    half = nx//2
    if not all(type(m) is int and m>=0 and m.bit_length()<=prod(dims) for m in masks):
        raise ValueError('Invalid occupied cells')
    def mirror(m):
        # Store one bit per permissible origin in the left half, with the
        # right half required at its reflection. No left/right interchange.
        rowmask = (1<<nx)-1
        image = 0
        for row in range(ny*nz):
            bits = (m>>(row*nx)) & rowmask
            reflected = int(format(bits,'0%db'%nx)[::-1],2)
            image |= (~(bits|reflected) & ((1<<half)-1))<<(row*half)
        return image

    def starts(fields,n,stride):
        # Intersection with the next slice erodes every run by one cell.
        # Exclude starts which would cross a row or layer boundary.
        live = fields
        line = (1<<stride)-1
        repeat = ((1<<(half*ny*nz))-1)//((1<<(n*stride))-1)
        valid = ((1<<(n*stride))-1)*repeat
        for k in range(1,n+1):
            if not all(live):
                return
            yield k,live
            if k<n:
                valid ^= (line<<((n-k)*stride))*repeat
                live = [v & (v>>stride) & valid for v in live]

    def collapse(field):
        # Union over height starts within each depth layer.
        first = ((1<<(half*ny*nz))-1)//((1<<(half*ny))-1)*((1<<half)-1)
        return first & union_rows(field)

    def union_rows(field):
        # Fold exactly ny rows, never round up across a layer boundary.
        out = 0
        for i in range(ny):
            out |= field>>(i*half)
        return out

    def intersect(fields):
        a = fields[0]
        for b in fields[1:]:
            a &= b
        return a

    def point(bits):
        z,v = divmod((bits & -bits).bit_length()-1,ny*half)
        y,x = divmod(v,half)
        return [x,y,z]

    best = {k:dict(cells=0,size=[0,0,0],starts=[]) for k in ('fixed','height','free')}
    for d,depth in starts([mirror(v) for v in masks],nz,ny*half):
        for h,height in starts(depth,ny,half):
            for w,room in starts(height,half,1):
                cells = 2*w*h*d
                size = [w,h,d]
                if cells>best['free']['cells']:
                    best['free'] = dict(cells=cells,size=size,starts=[point(v) for v in room])
                if cells>best['fixed']['cells']:
                    fixed = intersect(room)
                    if fixed:
                        best['fixed'] = dict(cells=cells,size=size,starts=[point(fixed) for v in room])
                if cells>best['height']['cells']:
                    axis = intersect([collapse(v) for v in room])
                    if axis:
                        x,_,z = point(axis)
                        column = sum(1<<(x+half*(y+ny*z)) for y in range(ny))
                        best['height'] = dict(cells=cells,size=size,starts=[point(v&column) for v in room])
    return best


def report():
    pin = sources()
    data,field = read(FIELD),read(BASE)
    dims,step = field['dims'],field['stepMm']
    shapes = ['short','middle','tall']
    masks = [int(data['individual'][k],16) for k in shapes]
    if masks[0]|masks[1]|masks[2]!=int(data['blockedHex'],16):
        raise ValueError('Different field')
    results = solve(dims,masks)
    if results['fixed']['cells']!=data['pair']['cells']:
        raise ValueError('Lost common control')
    demand, = [v for v in read(LIMITS)['rows'] if v['carriedM']==10]
    for r in results.values():
        r['litres'] = r['cells']*step**3/1e6
        r['labelsWithin'] = sum(v<=r['litres'] for v in demand['boundedL'][1:])
    pick = 'height' if results['height']['labelsWithin'] else 'free'
    trial = results[pick]
    chosen = {}
    if trial['labelsWithin']:
        for shape,start in zip(shapes,trial['starts'],strict=True):
            centre = [p+step*(o+a+n/2) for p,o,a,n in zip(field['originMm'],field['offsets'],
                                                         start,trial['size'],strict=True)]
            half = [step*n/2 for n in trial['size']]
            chosen[shape] = [dict(centerMm=[s*centre[0],*centre[1:]],halfMm=half) for s in (1,-1)]
    if pin!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=pin,dims=dims,stepMm=step,shapes=shapes,results=results,
                selected=pick if chosen else None,chosen=chosen,
                scope='Shared dimensions. Separate oracle positions per drawing, no donning rule.',
                installedVolume=None,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,allow_nan=False,indent=2)
        out.write('\n')
