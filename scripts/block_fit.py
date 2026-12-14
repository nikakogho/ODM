"""Search for two equal rectangular bins containing separated proxies. No physical layout."""
import argparse
from hashlib import sha256
from itertools import permutations, product, combinations
import json
from math import ceil, prod
from pathlib import Path
from scripts import block_volume as source

ROOT = source.ROOT


def hashes():
    files = ('scripts/block_fit.py','project/block-volume.json')
    return {**source.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def contains(a,b):
    return all(a[i]<=b[i] and b[i+3]<=a[i+3] for i in range(3))


def touches_volume(a,b):
    return all(a[i]<b[i+3] and b[i]<a[i+3] for i in range(3))


def subtract(space,box):
    if not touches_volume(space,box):
        return [space]
    out = []
    for i in range(3):
        for k,j in ((i,i+3),(i+3,i)):
            if space[i]<box[k]<space[i+3]:
                out.append(space[:j]+(box[k],)+space[j+1:])
    return out


def pack(items,capacity,order):
    empty = (0,0,0)+capacity
    free = [[empty],[empty]]
    placed = []
    priority = lambda d:(max(d),prod(d)) if order==0 else (prod(d),max(d))
    for index,dims in sorted(enumerate(items),key=lambda pair:priority(pair[1]),reverse=True):
        rotations = sorted(set(permutations(dims)))
        def candidates():
            for side,spaces in enumerate(free):
                for space in spaces:
                    extent = [space[j+3]-space[j] for j in range(3)]
                    for size in rotations:
                        room = tuple(v-s for v,s in zip(extent,size,strict=True))
                        if min(room)<0:
                            continue
                        box = space[:3]+tuple(space[j]+size[j] for j in range(3))
                        yield (tuple(sorted(room)),side,box)
        best = min(candidates(),default=None)
        if best is None:
            return None
        _,side,box = best
        placed.append((index,side,box))
        parts = sorted({v for space in free[side] for v in subtract(space,box)})
        free[side] = [v for v in parts if not any(u!=v and contains(u,v) for u in parts)]
    verify(items,capacity,placed)
    return placed


def verify(items,capacity,placed):
    if sorted(i for i,_,_ in placed)!=list(range(len(items))):
        raise ValueError('Missing or duplicated proxy')
    for i,side,box in placed:
        if side not in (0,1) or not contains((0,0,0)+capacity,box):
            raise ValueError('Outside bin')
        if sorted(box[j+3]-box[j] for j in range(3))!=sorted(items[i]):
            raise ValueError('Altered size')
    for (_,s,a),(_,t,b) in combinations(placed,2):
        if s==t and touches_volume(a,b):
            raise ValueError('Overlapping proxies')


def report():
    before = hashes()
    volume = json.loads((ROOT/'project/block-volume.json').read_bytes())
    if json.loads(json.dumps(source.report()))!=volume:
        raise ValueError('Changed reference')
    sizes = source.sizes(source.entries())
    items = [tuple(ceil(d) for d in v) for v in sizes]
    total = sum(map(prod,items))
    grid = [v for v in product(range(210,321,10),range(410,501,30),range(150,321,10))
            if v[0]>=v[2] and 2*prod(v)>=total]
    examples = []
    for dims in sorted(grid,key=lambda v:(prod(v),v)):
        for order in (0,1):
            placement = pack(items,dims,order)
            if placement:
                examples.append(dict(mm=dims,litres=round(2*source.litres(dims),5),order=order))
                break
    if before!=hashes() or not examples:
        raise ValueError('Unresolved search')
    return dict(sources=before,roundedLitres=total/1e6,tried=len(grid),found=len(examples),
                smallest=examples[0],leastDepth=min(examples,key=lambda r:(r['mm'][2],r['litres'])),
                turned={**examples[0],'mm':examples[0]['mm'][::-1]},installedLitres=None)

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
