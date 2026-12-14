"""Find the short shape's layout and compare two ways to move it back for the other shapes."""
import argparse
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import numpy as np

from scripts import rear_results as rear, rear_archive as archive

maps,search = rear.cases.maps,rear.cases.search
ROOT = maps.ROOT
OUTPUT = 'project/adjust-layout.json'
MARGIN = 1


def hashes():
    return {**rear.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/adjust_layout.py','scripts/rear_archive.py',archive.OUTPUT,rear.OUTPUT)}}


def allowance(grid,items):
    # Compute the required rearward displacement at the existing x,y.
    # Both sides are already included in each surface.
    offsets = {}
    for b in items:
        key = b['key']
        if key not in search.KEYS:
            continue
        x,y,z = b['centre']
        x,y = abs(x),y+150
        w,h,d = np.array(b['mm'])/2+MARGIN
        i,j = int(max(0,x-w)//2),int((y-h)//2)
        a,k = int(np.ceil((x+w)/2)),int(np.ceil((y+h)/2))
        if y<h or y+h>570 or x+w>310 or (key!='power' and x<w):
            raise ValueError('Outside drawing')
        shift = max(0.,float(z+d-grid[j:k,i:a].min()))
        if offsets.setdefault(key,shift)!=shift:
            raise ValueError('Asymmetry')
    return offsets


def move(base,offsets):
    items = deepcopy(base)
    for v in items:
        v['centre'][2] -= offsets.get(v['key'],0.)
        if v['centre'][2]-v['mm'][2]/2-MARGIN < -420:
            raise ValueError('Outside depth region')
    for a,b in combinations(items,2):
        gap = np.abs(np.subtract(a['centre'],b['centre']))-np.add(a['mm'],b['mm'])/2
        if gap.max()<MARGIN*sum(t['key'] in search.KEYS for t in (a,b)):
            raise ValueError('Box overlap')
    return items


def settings(short,shared):
    _,row = search.greedy(short,MARGIN,rear.bound.SLOPE)
    items = row['items']
    if any(allowance(short,items).values()):
        raise ValueError('Short map failed')
    offsets = allowance(shared,items)
    together = dict.fromkeys(offsets,max(offsets.values()))
    cases = []
    for name,delta in [('close',dict.fromkeys(offsets,0.)),('separate',offsets),('together',together)]:
        boxes = move(items,delta)
        if name!='close' and any(allowance(shared,boxes).values()):
            raise ValueError('Shared map failed')
        cases.append(dict(name=name,offsets=delta,items=boxes))
    return row['order'],cases


def rearrange(grids):
    hip,chest = grids['hip-broad'],grids['chest-broad']
    cases = []
    for name,grid in [('both',np.minimum(hip,chest)),('hip-broad',hip),('chest-broad',chest)]:
        _,row = search.greedy(grid,MARGIN,rear.bound.SLOPE)
        boxes = move(row['items'],{})
        if any(allowance(grid,boxes).values()):
            raise ValueError('Individual surface failed')
        cases.append(dict(name=name,order=row['order'],items=boxes))
    return cases


def replay(cases):
    rows = []
    for c in cases:
        for margin in (0,MARGIN):
            items = deepcopy(c['items'])
            for v in items:
                if v['key'] in search.KEYS:
                    v['mm'] = [d+2*margin for d in v['mm']]
            rows.append(dict(items=items,gap=c['name'],margin=margin))
    maps.ex.replay(rows)
    for c in cases:
        c['checks'] = [{k:r[k] for k in ('margin','motion','poses','perMesh')}
                       for r in rows if r['gap']==c['name']]
    # Preserve an actual overlap for comparing the close and shifted settings.
    first = cases[0]['checks'][0]['motion']['first'][0]
    _,frames = maps.layout.trials.frame_trials.frames()
    pose, = [q for clip,i,q in frames if clip==first['clip'] and i==first['frame']]
    return dict(**first,pose=pose)


def report(folder):
    before = hashes()
    shared,masks = maps.load(folder)
    prior = maps.layout.read(archive.OUTPUT)
    if masks!=prior['masks'] or not np.array_equal(shared,archive.decode(prior['rows'])):
        raise ValueError('Changed common surface')
    grids = {}
    for p in maps.layout.IDS:
        values = []
        for n in maps.layout.MESH:
            name = f'{p}-{n}.bin'
            data = (folder/name).read_bytes()
            if sha256(data).hexdigest()!=masks[name]:
                raise ValueError('Changed individual surface')
            values.append(np.frombuffer(data,'<i2').reshape(maps.SHAPE))
        grids[p] = np.minimum.reduce(values)
    order,cases = settings(grids['short'],shared)
    offsets = {p:allowance(grid,cases[0]['items']) for p,grid in grids.items()}
    cases.extend(rearrange(grids))
    example = replay(cases)
    if hashes()!=before:
        raise ValueError('Sources changed')
    return dict(sources=before,order=order,margin=MARGIN,offsets=offsets,
                surfaces={p:archive.encode(g) for p,g in grids.items()},settings=cases,example=example)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,separators=(',',':'),allow_nan=False),file=stream)
