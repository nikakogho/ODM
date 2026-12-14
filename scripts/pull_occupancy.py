"""Separate a blocked point from a blocked support in the fixed waist replay."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import fixed_bends as prior

ROOT,READ = prior.ROOT,prior.READ
JS = 'scripts/pull_occupancy.js'
OUTPUT = 'project/pull-occupancy.json'


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed path comparison')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            [JS,'scripts/pull_occupancy.py',prior.OUTPUT]}


def summarize(table,k,kg,times,n):
    path = np.array([[r[k][0] for r in grid] for grid in table.values()])
    scores = np.array([[r[k][1:] for r in grid] for grid in table.values()])
    if path.shape!=(13,len(times),12) or scores.shape!=(13,len(times),3,3):
        raise ValueError('Missing observations')
    ref = prior.summarize(path,kg,times,n)
    if n==32 and ref!=READ(prior.OUTPUT)['cases'][kg]:
        raise ValueError('Changed segment screen')
    bits,sides,gaps = scores.transpose(3,0,1,2)
    bits,sides = bits.astype(int),sides.astype(int)
    if (not np.isfinite(gaps).all() or not np.array_equal(bits>0,gaps<=1e-7)
            or not np.array_equal(sides>0,bits>0)):
        raise ValueError('Invalid occupancy')
    hit = (bits>0).any(2)
    common = ((path&4)>0).all(2)
    peak = (path!=0).all(2)
    best = path[:,:,ref['best']]!=0
    def overlap(mask):
        return dict(scenes=int(mask.sum()),inside=int((hit&mask).sum()),outside=int((~hit&mask).sum()))
    loop = {}
    for clip in sorted({k for k,_ in times}):
        keep = [j for j,(c,_) in enumerate(times) if c==clip]
        loop[clip] = dict(hits=int(hit[:,keep].sum()),frames=int(hit[:,keep].any(0).sum()))
    return dict(scenes=int(hit.size),blocked=int(hit.sum()),distinct=int(hit.any(0).sum()),
                profiles=int(hit.any(1).sum()),byProfile=hit.sum(1).tolist(),clips=loop,
                byModel=(bits>0).sum((0,1)).tolist(),allModels=int((bits>0).all(2).sum()),
                bySide=[int(((sides&b)!=0).any(2).sum()) for b in [1,2]],
                byPart=[int(((bits&b)!=0).any(2).sum()) for b in [16,8,32]],
                worstMm=round(float(gaps.min()),4),everyLast=overlap(common),everyPath=overlap(peak),
                best=overlap(best),probes=[dict(mm=x,total=int((gaps.min(2)<=x+1e-7).sum()))
                                         for x in [0,5,10,20,30]])


def sample(original,raised):
    rows,times,standing = prior.prior.replay.samples(original,raised)
    rows = [{k:r[k] for k in ['pose','hands','changes']} for r in rows]
    return rows,times,standing


def report(original,raised,resolution):
    identity = sources()
    rows,times,standing = sample(original,raised)
    payload = dict(standing=standing,options=prior.b.OPTIONS,resolution=resolution,rows=rows)
    data = json.loads(subprocess.check_output(['node',JS],text=True,cwd=ROOT,
                      input=json.dumps(payload,allow_nan=False)))
    results = {kg:summarize(data,k,kg,times,resolution) for k,kg in enumerate(standing)}
    if sources()!=identity:
        raise ValueError('Different inputs')
    return dict(sources=identity,resolution=resolution,cases=results)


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
