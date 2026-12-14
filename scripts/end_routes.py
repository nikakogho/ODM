"""Screen a fixed bilateral one-bend path grid, then audit all common survivors."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import high_paths as previous

ROOT,READ = previous.ROOT,previous.READ
OUTPUT = 'project/end-routes.json'
JS = ['scripts/end_routes.js','scripts/route_review.js']
GRID = list(product(range(155,656,100),range(-150,751,150),range(-500,1,100)))
WALL = previous.WALL


def sources():
    if READ(previous.OUTPUT)['sources']!=previous.sources():
        raise ValueError('Changed path evidence')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [previous.OUTPUT,*JS,'scripts/end_routes.py']}


def summarize(grid,table,n):
    controls = READ(previous.OUTPUT)['cases']['450']
    results = {}
    for kg,old in controls.items():
        def extract(key):
            return np.array([p[kg][key] for p in table.values()])
        arms,body,registered,still = map(extract,['arms','body','registered','still'])
        def count(mask):
            return int(np.count_nonzero(mask))
        if (arms.shape!=(13,7768,len(grid['sizes']),2) or not np.isfinite(arms).all()
                or body.shape!=arms.shape[:3] or registered[:,:,0].size!=old['registered']):
            raise ValueError('Incomplete replay')
        ref = (registered[:,:,0]&WALL)==0
        if n==32 and count(ref)!=old['matched']:
            raise ValueError('Original wall filter changed')
        rows = []
        for j,r in enumerate(grid['sizes']):
            dist = arms[:,:,j,:]
            minimum = dist.min(axis=2)
            if minimum.min()<=1e-7:
                raise ValueError('Independent nearest distance check found contact')
            path = registered[:,:,j+1]
            valid = (path&WALL)==0
            fixed = still[:,:,j+1]
            keep = (fixed&WALL)==0
            rows.append(dict(id=r['k'],point=GRID[r['k']],shortMm=round(r['min'],3),longMm=round(r['max'],3),
                armGapMm=dist.min(axis=(0,1)).round(5).tolist(),
                within=[count(minimum<=v) for v in [5,10,20,30]],
                otherBody=count(body[:,:,j]),matched=count(ref&valid),lost=count(ref&~valid),
                gained=count(~ref&valid),crossings=count(path[valid]),still=count(keep),
                stillCrossings=count(fixed[keep]),standing=count(keep[:,0])))
        results[kg] = dict(scenes=old['scenes'],registered=old['registered'],control=count(ref),rows=rows)
    if any(v['inside'] for v in grid['counts']):
        raise ValueError('Occupied endpoint')
    return dict(resolution=n,sources=sources(),tested=len(GRID),endpoints=grid['counts'],
                priority=grid['kept'][0],all=grid['kept'][1],cases=results)


def report(original,raised,n):
    identity = sources()
    rows,times,standing = previous.replay.samples(original,raised)
    loc = previous.loc
    points = {kg:loc.positions(c,kg)[loc.GRID.index((450,0))]['points'] for kg,c in standing.items()}
    payload = dict(rows=rows,times=times,standing=standing,points=points,options=previous.OPTIONS,resolution=n)
    def run(js,**extra):
        return json.loads(subprocess.check_output(['node',js],cwd=ROOT,
                          input=json.dumps(dict(**payload,**extra),allow_nan=False),text=True))
    grid = run(JS[0])
    ids = [r['k'] for r in grid['sizes']]
    if not ids or set(ids)!=set.intersection(*map(set,grid['kept'][1])):
        raise ValueError('Revisit candidate set')
    data = summarize(grid,run(JS[1],ids=ids),n)
    if data['sources']!=identity:
        raise ValueError('Changed inputs')
    return data


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','raised','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    parser.add_argument('--resolution',type=int,default=32,choices=[32,64])
    args = parser.parse_args()
    result = report(args.original,args.raised,args.resolution)
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
