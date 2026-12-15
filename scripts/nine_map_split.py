"""Two rectangular virtual volumes on the frozen torso grid, one separating axis at a time."""
import argparse
from hashlib import sha256
import json
from math import isfinite, prod
from pathlib import Path

from scripts import nine_map_adjust as adjust, nine_stock_trade as stock

ROOT,read,require = adjust.ROOT,adjust.read,adjust.require
OUTPUT = 'project/nine-map-split.json'


def slices(dims,blocked,axis):
    """Store the largest cross section per interval on the separating axis."""
    order = (axis,(axis+1)%3,(axis+2)%3)
    nx,ny,nz = (dims[k] for k in order)
    bits = [[0]*ny for _ in range(nz)]
    for i in blocked:
        c = i%dims[0], i//dims[0]%dims[1], i//(dims[0]*dims[1])
        x,y,z = (c[k] for k in order)
        bits[z][y] |= 1<<x
    whole,outer = {},{}
    def save(bank,x,X,y,Y,z,Z):
        area = (Y-y)*(Z-z)
        if (x,X) not in bank or bank[x,X][0]<area:
            bank[x,X] = (area,y,Y,z,Z)
    # With no complete cell in one direction, the outer interval may span two layers.
    # The x case needs all translations because a separating cut can lie anywhere.
    for x in range(nx):
        save(outer,x,min(nx,x+2),0,ny,0,nz)
    save(outer,0,nx,0,min(ny,2),0,nz)
    save(outer,0,nx,0,ny,0,min(nz,2))
    full = (1<<nx)-1
    for z in range(nz):
        rows = [0]*ny
        for Z in range(z+1,nz+1):
            rows = [a|b for a,b in zip(rows,bits[Z-1],strict=True)]
            for y in range(ny):
                mask = 0
                for Y in range(y+1,ny+1):
                    mask |= rows[Y-1]
                    if mask==full:
                        break
                    x = 0
                    for X in range(nx+1):
                        if X!=nx and not (mask&(1<<X)):
                            continue
                        if x<X:
                            save(whole,x,X,y,Y,z,Z)
                            save(outer,max(0,x-1),min(nx,X+1),max(0,y-1),min(ny,Y+1),
                                 max(0,z-1),min(nz,Z+1))
                        x = X+1
    return whole,outer


def separated(bank,axis,n):
    # Clip a run to each side of a separating plane. No y/z constraint crosses that plane.
    best,plan = 0,[]
    for cut in range(n+1):
        left,right = (0,None),(0,None)
        for (x,X),(area,y,Y,z,Z) in bank.items():
            a = area*(min(cut,X)-x)
            b = area*(X-max(cut,x))
            if a>left[0]:
                left = a, ((x,y,z),(min(cut,X),Y,Z))
            if b>right[0]:
                right = b, ((max(cut,x),y,z),(X,Y,Z))
        total = left[0]+right[0]
        if total>best or (total==best and len(plan)<2 and left[0] and right[0]):
            best,plan = total,[]
            for size,corners in (left,right):
                if not size:
                    continue
                lo,hi = ([v[(k-axis)%3] for k in range(3)] for v in corners)
                plan.append(dict(lo=lo,hi=hi,cells=size))
    return best,plan


def solve(dims,blocked,step_mm):
    require(len(dims)==3 and all(type(n) is int and n>0 for n in dims),'Invalid dimensions')
    require(isfinite(step_mm) and step_mm>0,'Invalid step')
    blocked = list(blocked)
    require(len(set(blocked))==len(blocked) and all(type(i) is int and 0<=i<prod(dims)
                                                   for i in blocked),'Invalid mask')
    whole,upper,boxes = 0,0,[]
    for axis,n in enumerate(dims):
        runs,outer = slices(dims,blocked,axis)
        count,plan = separated(runs,axis,n)
        if (count,len(plan))>(whole,len(boxes)):
            whole,boxes = count,plan
        upper = max(upper,separated(outer,axis,n)[0])
    unit = step_mm**3/1e6
    return dict(wholeCells=whole,wholeL=unit*whole,boxes=[dict(b,litres=unit*b['cells']) for b in boxes],
                maxCells=upper,maxLitres=unit*upper)


def sources():
    pin = {}
    for study in (adjust,stock):
        src = study.sources()
        require(src==read(study.OUTPUT)['sources'],'Changed input '+study.OUTPUT)
        for k,v in src.items():
            require(pin.setdefault(k,v)==v,'Conflicting inputs')
    for k in (adjust.OUTPUT,stock.OUTPUT,'scripts/nine_map_split.py'):
        pin[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pin


def report():
    pin = sources()
    base,trade = read(adjust.OUTPUT),read(stock.OUTPUT)
    dims,step,nominal = base['dims'],base['stepMm'],base['nominalL']
    ten, = [v for v in trade['rows'] if v['carriedM']==10]
    ref, = [v for v in trade['rows'] if v['carriedM']==50]
    labels = ten['labelL']
    require(ref['idealL']==nominal and len(labels)==3,'Changed label comparison')
    rows = []
    for shape in ('common','short'):
        for mask in ('guarded','openTube'):
            src, = [r for r in base['rows'] if r['shape']==shape and r['mask']==mask]
            bits = int(src['blockedHex'],16)
            require(bits.bit_length()<=prod(dims),'Mask outside grid')
            result = solve(dims,[i for i in range(prod(dims)) if bits&(1<<i)],step)
            require(src['wholeCells']<=result['wholeCells']<=2*src['wholeCells']
                    and result['wholeCells']<=result['maxCells']<=2*src['maxCells'],'Changed single comparison')
            rows.append(dict(shape=shape,mask=mask,**result,singleL=src['wholeL'],
                             labelsWithinWhole=sum(v<=result['wholeL'] for v in labels),
                             nominalExcluded=result['maxLitres']<nominal))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,dims=dims,stepMm=step,nominalL=nominal,labelsL=labels,
                labelOrder=trade['labelOrder'],tenIdealL=ten['idealL'],rows=rows,
                scope='At most two interior-disjoint axis-aligned boxes. No required gaps. '
                      'Whole-cell witnesses have half-open bounds. Fractional maxima are upper bounds only.',
                actualPacking=None,physicalFit=None,adjustmentVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
