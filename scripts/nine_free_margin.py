"""Single-layer sensitivity of the guarded full-recording mirrored free field."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import ceil,prod
from pathlib import Path

from scripts import nine_free_shape as field

ROOT,read = field.ROOT,field.read
INPUT = 'project/nine-free-frames.json'
OUTPUT = 'project/nine-free-margin.json'


def shrink(dims,blocked,neighbors,unknown):
    """Remove one simultaneous layer from the free set before reflecting sides."""
    if (len(dims)!=3 or any(type(d) is not int or d<=0 for d in dims)
            or type(blocked) is not int or blocked<0 or blocked.bit_length()>prod(dims)
            or neighbors not in (6,26) or type(unknown) is not bool):
        raise ValueError('Invalid field or adjacency')
    nx,ny,nz = dims
    offsets = [(i,j,k) for i,j,k in product((-1,0,1),repeat=3)
               if (i or j or k) and (neighbors==26 or abs(i)+abs(j)+abs(k)==1)]
    result = blocked
    for index in range(nx*ny*nz):
        if blocked>>index & 1:
            continue
        x,y,z = index%nx,index//nx%ny,index//(nx*ny)
        for i,j,k in offsets:
            a,b,c = x+i,y+j,z+k
            inside = 0<=a<nx and 0<=b<ny and 0<=c<nz
            excluded = bool(blocked>>(a+nx*(b+ny*c)) & 1) if inside else unknown
            if excluded:
                result |= 1<<index
                break
    return result


def sources():
    pin = dict(read(INPUT)['sources'])
    for k,v in pin.items():
        if sha256((ROOT/k).read_bytes()).hexdigest()!=v:
            raise ValueError('Changed source '+k)
    for k in (INPUT,'scripts/nine_free_margin.py','scripts/nine_free_shape.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def report():
    pin = sources()
    source = read(INPUT)
    dims,step = source['dims'],source['stepMm']
    blocked = int(source['blockedHex'],16)
    original = field.analyze(dims,blocked,step)
    if original!=source['rows']['guarded'] or source['gridPoses']!=7912:
        raise ValueError('Changed guarded control')
    demands = [r for r in source['comparisons'] if r['carriedM']==10]
    ideal, = [r for r in demands if r['basis']=='ideal']
    catalogue = min((r for r in demands if r['basis']!='ideal'),key=lambda r:r['perSideL'])
    if len(demands)!=6 or any(r['cellsPerSide']!=ceil(r['perSideL']*1e6/step**3) for r in demands):
        raise ValueError('Changed demand comparison')
    capacity = original['mirrored']['largest']
    rows = []
    for neighbors,unknown in product((6,26),(False,True)):
        mask = shrink(dims,blocked,neighbors,unknown)
        data = field.analyze(dims,mask,step)
        clear = data['mirrored']['largest']
        rows.append(dict(neighbors=neighbors,unknown=unknown,**data,
                         retainedFraction=clear/capacity,
                         catalogueRoomCells=clear-catalogue['cellsPerSide'],
                         catalogueRoomMl=1000*(data['mirrored']['largestL']-catalogue['perSideL']),
                         idealRoomCells=clear-ideal['cellsPerSide']))
    if pin!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=pin,dims=dims,stepMm=step,gridPoses=source['gridPoses'],
                original=original,rows=rows,catalogue=catalogue,ideal=ideal,
                scope='One simultaneous boundary layer on the full guarded field. Unknown outside '
                      'excludes boundary cells. Components always share faces. Volumes are per side.',
                physicalTolerance=None,actualPacking=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
