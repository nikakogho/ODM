"""Count arbitrary face-connected regions on the archived lower field."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import ceil, prod
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-free-shape.json'
FIELD = 'project/nine-band-pair.json'
BOXES = 'project/nine-band-adjust.json'
STOCK = 'project/nine-stock-scope.json'
SMALL = 'project/nine-small-catalogue.json'
STOP = 'project/nine-band-replay.json'


def read(path):
    return json.loads((ROOT/path).read_bytes())


def sources():
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (FIELD,BOXES,STOCK,SMALL,STOP,'scripts/nine_free_shape.py')}


def connected(cells,step):
    todo = cells.copy()
    largest = components = 0
    while todo:
        stack = [todo.pop()]
        components += 1
        count = 0
        while stack:
            x,y,z = stack.pop()
            count += 1
            for p in ((x-1,y,z),(x+1,y,z),(x,y-1,z),(x,y+1,z),(x,y,z-1),(x,y,z+1)):
                if p in todo:
                    todo.remove(p)
                    stack.append(p)
        largest = max(largest,count)
    unit = step**3/1e6
    return dict(free=len(cells),largest=largest,components=components,
                freeL=len(cells)*unit,largestL=largest*unit)


def analyze(dims,blocked,step):
    nx,ny,nz = dims
    if min(dims)<=0 or nx%2 or blocked<0 or blocked.bit_length()>prod(dims) or step<=0:
        raise ValueError('Invalid half-field')
    left,right = set(),set()
    for x,y,z in product(range(nx),range(ny),range(nz)):
        if (blocked>>(x+nx*(y+ny*z)))&1:
            continue
        if x<nx//2:
            left.add((x,y,z))
        else:
            right.add((nx-1-x,y,z))
    return dict(left=connected(left,step),right=connected(right,step),
                mirrored=connected(left & right,step))


def check_box(dims,mask,start,size):
    nx,ny,nz = dims
    if any(a<0 or a+b>n or b<=0 for a,b,n in zip(start,size,(nx//2,ny,nz),strict=True)):
        raise ValueError('Box leaves half-field')
    for x,y,z in product(*(range(a,a+b) for a,b in zip(start,size,strict=True))):
        if any((mask>>(u+nx*(y+ny*z)))&1 for u in (x,nx-1-x)):
            raise ValueError('Lost adjusted box control')


def report():
    pins = sources()
    field,boxes,stock,small,stop = map(read,(FIELD,BOXES,STOCK,SMALL,STOP))
    dims,step = field['dims'],field['stepMm']
    shapes = boxes['shapes']
    masks = [int(field['individual'][k],16) for k in shapes]
    shared,surface = int(field['blockedHex'],16),int(field['surfaceHex'],16)
    if not (boxes['sources'][FIELD]==pins[FIELD] and boxes['sources'][STOCK]==pins[STOCK]
            and boxes['dims']==dims and boxes['stepMm']==step and field['gridPoses']==741
            and shapes==['short','middle','tall'] and shared==masks[0]|masks[1]|masks[2]
            and not surface & ~shared and stop['chosen']==boxes['chosen'] and stop['stopped']):
        raise ValueError('Changed comparison')
    controls = {}
    for name in ('fixed','height'):
        box = boxes['results'][name]
        if 2*prod(box['size'])!=box['cells']:
            raise ValueError('Changed box counts')
        for mask,start in zip(masks,box['starts'],strict=True):
            check_box(dims,shared if name=='fixed' else mask,start,box['size'])
        controls[name] = box['cells']//2
    if 2*controls['fixed']!=field['pair']['cells']:
        raise ValueError('Lost fixed control')
    rows = [dict(shape=k,mask='guarded',**analyze(dims,m,step))
            for k,m in zip(shapes,masks,strict=True)]
    rows.extend(dict(shape='common',mask=k,**analyze(dims,m,step))
                for k,m in [('guarded',shared),('surface',surface)])
    # Unlike a sum of left and right volumes, this preserves equal stock on each side.
    limits = {}
    for row in rows[-2:]:
        limits[row['mask']] = dict(mirrored=row['mirrored']['largestL'],
                                   separate=min(row[k]['largestL'] for k in ('left','right')))
    comparisons = []
    for r in stock['rows']:
        carried = r['carriedM']
        if carried not in (10,32,50):
            continue
        demands = dict(zip(stock['basis'],[v/2 for v in r['boundedL']],strict=True))
        for item in small['rows']:
            estimate = item['coveredMl']/1000*(carried-stock['coveredActiveLowerM'])/(10-stock['coveredActiveLowerM'])
            if carried==32 and abs(estimate*2-item['pair32L'])>1e-10:
                raise ValueError('Changed catalogue ratio')
            demands['ACS-0009-1 '+str(item['litres'])+' L'] = estimate
        for basis,need in demands.items():
            margins = {k:{rule:cap-need for rule,cap in v.items()} for k,v in limits.items()}
            comparisons.append(dict(carriedM=carried,basis=basis,perSideL=need,
                                    cellsPerSide=ceil(need*1e6/step**3),roomPerSideL=margins))
    if sources()!=pins or len(comparisons)!=18:
        raise ValueError('Changed sources or missing comparisons')
    return dict(sources=pins,dims=dims,stepMm=step,gridPoses=field['gridPoses'],
                controlsPerSide=controls,rows=rows,commonPerSideL=limits,comparisons=comparisons,
                scope='Whole cells connected by faces within each half. Equal inventory and symmetric '
                      'active spans. No centroid target. Archived masks omit the later hand collision.',
                actualPacking=None,physicalFit=None,loadedMotion=None,fullReplay=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
