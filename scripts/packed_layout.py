"""Compare the optimal grid placement to a direct triangle refinement of its footprints."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from math import floor
from pathlib import Path
import subprocess
from scripts import packed_search as search

ROOT,study = search.ROOT,search.study
JS = 'scripts/packed_clip.js'
OUTPUT = 'project/packed-layout.json'


def hashes():
    return {**search.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (JS,'scripts/divided_space.js','scripts/packed_layout.py')}}


def footprints(items):
    boxes = []
    for v in items:
        if v['key'] not in search.search.KEYS:
            continue
        x,y,_ = v['centre']
        w,h = (d/2+search.MARGIN for d in v['mm'][:2])
        boxes.append(dict(key=v['key'],rect=[x-w,x+w,y-h,y+h],limit=-60))
    return boxes


def depths(items):
    boxes = footprints(items)
    _,rows = study.maps.layout.trials.frame_trials.frames()
    def run(n):
        batch = dict(n=n,frames=[q for _,_,q in rows],boxes=boxes)
        raw = subprocess.run(['node',JS],cwd=ROOT,input=json.dumps(batch,allow_nan=False).encode(),
                             capture_output=True,check=True,timeout=480)
        return json.loads(raw.stdout)
    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(pool.map(run,study.maps.layout.MESH))
    return [dict(key=b['key'],rect=b['rect'],limits=list(v)) for b,v in zip(boxes,zip(*values,strict=True),strict=True)]


def refine(items,records):
    if [r['rect'] for r in records]!=[b['rect'] for b in footprints(items)]:
        raise ValueError('Changed footprint')
    out = deepcopy(items)
    for v in out:
        if v['key'] in search.search.KEYS:
            limit = min(min(r['limits']) for r in records if r['key']==v['key'])
            z = floor(100*limit-1e-5)/100-v['mm'][2]/2-search.MARGIN
            v['centre'][2] = max(v['centre'][2],z)
    study.move(out,{})
    return out


def report():
    before = hashes()
    surface = search.grid()
    rows = [search.solve(surface,j) for j in (0,1)]
    items = rows[0]['items']
    if items!=rows[1]['items']:
        raise ValueError('Different endpoint layouts')
    records = depths(items)
    print(records,flush=True)
    cases = [dict(name='grid',items=items),dict(name='refined',items=refine(items,records))]
    example = study.replay(cases)
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,rows=rows,depths=records,cases=cases,example=example)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
