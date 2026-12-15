"""Compare shape sensitivity on the complete pose field and retain one shared region."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import prod
from pathlib import Path

from scripts import nine_free_margin as margin

ROOT,read = margin.ROOT,margin.read
DIRECT = 'project/nine-direct-field.json'
OUTPUT = 'project/nine-region.json'


def largest(dims,blocked):
    """Select one mirrored connected component. The blocked set includes any margin."""
    if (len(dims)!=3 or any(type(n) is not int or n<=0 for n in dims)
            or dims[0]%2 or type(blocked) is not int or blocked<0 or blocked.bit_length()>prod(dims)):
        raise ValueError('Invalid mirrored field')
    nx,ny,nz = dims
    todo = set()
    for x,y,z in product(range(nx//2),range(ny),range(nz)):
        i = nx*(y+ny*z)
        if not ((blocked>>(i+x) | blocked>>(i+nx-1-x))&1):
            todo.add((x,y,z))
    best = []
    while todo:
        start = min(todo)
        todo.remove(start)
        batch = [start]
        for x,y,z in batch:
            for p in ((x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)):
                if p in todo:
                    todo.remove(p)
                    batch.append(p)
        if len(batch)>len(best):
            best = batch
    return [list(p) for p in sorted(best)]


def measure(dims,mask,step):
    occupied = margin.shrink(dims,mask,6,True)
    cells = largest(dims,occupied)
    raw = len(largest(dims,mask))
    rows = []
    for n,out in product((6,26),(False,True)):
        size = len(cells) if n==6 and out else len(largest(dims,margin.shrink(dims,mask,n,out)))
        rows.append(dict(neighbors=n,unknown=out,count=size,perSideL=size*step**3/1e6))
    return cells,dict(raw=raw,rawL=raw*step**3/1e6,rows=rows)


def report():
    field = read(margin.INPUT)
    grid = read(margin.field.FIELD)
    direct = read(DIRECT)
    dims,step = field['dims'],field['stepMm']
    if any(d['stepMm']!=step or d['dims']!=dims for d in (direct,grid)) or not (
            field['gridPoses']==direct['gridPoses']==7912 and field['surfaceHex']==direct['surfaceHex']):
        raise ValueError('Changed field')
    guard,surface = (int(field[k],16) for k in ('blockedHex','surfaceHex'))
    blocked = int(direct['blockedHex'],16)
    if blocked&~guard or surface&~blocked or blocked!=(
            surface|int(direct['insideHex'],16)|int(direct['unresolvedHex'],16)):
        raise ValueError('Inconsistent exclusions')
    cases = {}
    for name,mask in [('guarded',guard),('surface',surface),('direct',blocked)]:
        cells,cases[name] = measure(dims,mask,step)
    baseline = read(margin.OUTPUT)
    if [r['count'] for r in cases['guarded']['rows']]!=[r['mirrored']['largest'] for r in baseline['rows']]:
        raise ValueError('Boundary control changed')
    if not all(lo['count']<=v['count']<=hi['count'] for lo,v,hi in zip(
            cases['guarded']['rows'],cases['direct']['rows'],cases['surface']['rows'],strict=True)):
        raise ValueError('Invalid subset')
    comparisons = [dict(carriedM=r['carriedM'],basis=r['basis'],cellsPerSide=r['cellsPerSide'],
                        perSideL=r['perSideL'],roomCells=len(cells)-r['cellsPerSide'])
                   for r in field['comparisons']]
    pins = {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in (
        DIRECT,margin.OUTPUT,margin.INPUT,margin.field.FIELD,'scripts/nine_region.py','scripts/nine_free_margin.py')}
    return dict(sources=pins,dims=dims,stepMm=step,offsets=grid['offsets'],originMm=grid['originMm'],
                gridPoses=field['gridPoses'],cases=cases,cells=cells,perSideL=len(cells)*step**3/1e6,
                comparisons=comparisons,neighbors=6,unknown=True,
                scope='One shared reflected region. Remove one face layer and exclude field edges. '
                      'Select largest connected component. The grid step is a sensitivity only.',
                actualPacking=None,physicalFit=None,adjustmentVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(result['cases'])
