"""Recheck every candidate and unpack all bands into their 17 rigid proxies."""
import argparse
from hashlib import sha256
from itertools import combinations,permutations
import json
from math import ceil,fsum,prod
from pathlib import Path

from scripts import divided_search as search

ROOT = search.ROOT
MARGINS = (0,2,6,10)


def hashes():
    paths = ['scripts/divided_cases.py','desk/divided-boxes.js']
    return {**search.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def unpack(bands,margin,options):
    items = []
    for group,band,choices in zip(search.inventory(),bands,options,strict=True):
        if tuple(band) not in choices:
            raise ValueError('Outside free cells')
        y,z,h,d,w = band
        count = len(group['indices'])
        def size(dx,dy,dz):
            return [10*ceil((dy+margin)/10),10*ceil((dz+margin)/10),count*ceil(dx+margin)]
        shapes = sorted({s for s in permutations(group['dims']) if size(*s)==[h,d,w]})
        if not shapes:
            raise ValueError('Altered size')
        for j,index in enumerate(group['indices']):
            x = (2*j+1-count)*w/(2*count)
            items.append(dict(index=index,mm=list(shapes[0]),kg=group['kg']/count,centre=[x,y+h/2,z+d/2]))
    for a,b in combinations(bands,2):
        if all(a[k]<b[k]+b[k+2] and b[k]<a[k]+a[k+2] for k in (0,1)):
            raise ValueError('Overlapping bands')
    items.sort(key=lambda v:v['index'])
    entries = search.volume.entries()
    if len(items)!=len(entries):
        raise ValueError('Inventory length')
    for i,(v,size) in enumerate(zip(items,search.volume.sizes(entries),strict=True)):
        if v['index']!=i or sorted(v['mm'])!=sorted(size) or v['kg']!=entries[i]['mass_kg']:
            raise ValueError('Item mismatch')
    def separation(a,b):
        return max(abs(a['centre'][k]-b['centre'][k])-(a['mm'][k]+b['mm'][k])/2 for k in (0,1,2))
    gap = min(separation(a,b) for a,b in combinations(items,2))
    if gap<margin-1e-7:
        raise ValueError('Insufficient separation')
    kg = fsum(v['kg'] for v in items)
    centre = [fsum(v['kg']*v['centre'][k] for v in items)/kg for k in (0,1,2)]
    if abs(centre[0])>1e-9:
        raise ValueError('Asymmetry')
    return dict(items=items,centre=centre,kg=kg,gap=round(gap,6),
                litres=round(fsum(prod(v['mm']) for v in items)/1e6,8),
                frontKg=fsum(v['kg'] for v in items if v['centre'][2]>0))


def validate(result,space):
    choices = search.candidates(space,result['margin'])
    if result['counts']!=list(map(len,choices)):
        raise ValueError('Changed choices')
    if result['status']=='INFEASIBLE':
        return None
    if result['status'] not in ('OPTIMAL','FEASIBLE'):
        raise ValueError('Incomplete run')
    candidate = unpack(result['bands'],result['margin'],choices)
    for value,key in zip(candidate['centre'][1:],('vertical','target'),strict=True):
        low,high = result[key]
        if not low<=value<=high:
            raise ValueError('Mass centre outside window')
    return candidate


def report(folder):
    before = hashes()
    space = search.grids()
    runs = []
    for margin in MARGINS:
        raw = json.loads((folder/f'band-{margin}'/'search.json').read_bytes())
        row = raw['result']
        if raw['sources']!=search.hashes() or row['margin']!=margin:
            raise ValueError('Search mismatch')
        runs.append(dict(search=row,layout=validate(row,space)))
    if before!=hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before,plan=search.PLAN,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
