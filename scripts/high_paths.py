"""Compare the complete virtual paths on identical poses for two pull heights."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import fixed_bends as prior, pelvis_lock as replay, pull_locations as loc

ROOT,READ = prior.ROOT,prior.READ
JS = 'scripts/high_paths.js'
OUTPUT = 'project/high-paths.json'
HEIGHTS = [300,450]
OPTIONS = prior.b.OPTIONS
WALL = 4096


def sources():
    if READ(loc.OUTPUT)['sources']!=loc.sources():
        raise ValueError('Changed input')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [loc.OUTPUT,prior.OUTPUT,JS,'scripts/high_paths.py']}


def measure(original,raised,resolution):
    identity = sources()
    rows,times,standing = replay.samples(original,raised)
    points = {kg:[loc.positions(c,kg)[loc.GRID.index((h,0))]['points'] for h in HEIGHTS]
              for kg,c in standing.items()}
    payload = dict(standing=standing,rows=rows,options=OPTIONS,points=points,resolution=resolution)
    result = json.loads(subprocess.check_output(['node',JS],text=True,cwd=ROOT,
                        input=json.dumps(payload,allow_nan=False)))
    if sources()!=identity or len(result)!=13 or len(times)!=7768:
        raise ValueError('Unexpected inputs')
    return dict(sources=identity,resolution=resolution,points=points,times=times,result=result)


def summarize(data):
    if data['sources']!=sources():
        raise ValueError('Changed sources')
    n = data['resolution']
    cases = {}
    for kg,points in data['points'].items():
        def extract(key):
            return np.array([v[kg][key] for v in data['result'].values()],dtype=np.int32)
        arms,full,still = map(extract,['arms','registered','still'])
        valid = ((full&WALL)==0).all(axis=2)
        matched = valid.all(axis=2)
        if full.shape[2:]!=(3,24) or not matched.any():
            raise ValueError('Invalid comparison')
        common = full[matched]
        flags = np.bitwise_or.reduce(common,axis=1)
        neutral = ((still&WALL)==0).all(axis=2)
        if not neutral[:,0].all():
            raise ValueError('Missing standing comparison')
        def count(mask):
            return int(np.count_nonzero(mask))
        for j,h in enumerate(HEIGHTS):
            subset = arms[:,:,j*12:(j+1)*12]
            if subset.shape!=(13,7768,12):
                raise ValueError('Unexpected grid')
            if j==0:
                before = prior.summarize(subset,kg,data['times'],n)
                if n==32 and before!=READ(prior.OUTPUT)['cases'][kg]:
                    raise ValueError('Lost original control')
            rows = []
            for i,option in enumerate(OPTIONS):
                k = j*12+i
                x = subset[:,:,i]
                y = flags[:,k]
                hit = x!=0
                rows.append(dict(**option,hits=count(hit),frames=count(hit.any(0)),profiles=count(hit.any(1)),
                    segments=[count(x&bit) for bit in [1,2,4]],onlyLast=count(x==4),
                    own=count(valid[:,:,k]),complete=count(y),unanimous=count((common[:,:,k]!=0).all(1)),
                    path=[count(y&bit) for bit in [1,2,4]],body=[count(y&bit) for bit in [8,16,32,64,128]],
                    standing=count(still[:,0,k]),otherPoses=count(still[:,1:,k][neutral[:,1:]])))
            first = (subset&1)!=0
            second = (subset&6)!=0
            a,b = first.all(2),second.all(2)
            lower = int(first.sum((0,1)).argmin())
            upper = int(second.sum((0,1)).argmin())
            cases.setdefault(str(h),{})[kg] = dict(
                scenes=int(subset[:,:,0].size),best=int((subset!=0).sum((0,1)).argmin()),
                byShape=int((subset!=0).sum(1).min(1).sum()),byFrame=count((subset!=0).all(2)),
                everyFirst=count(a),everySecond=count(b),both=count(a&b),
                bestFirst=lower,bestSecond=upper,secondHits=second.sum((0,1)).tolist(),
                disconnected=count(first[:,:,lower]|second[:,:,upper]),
                everyLast=count(((subset&4)!=0).all(2)),right=points[j][1],
                registered=int(matched.size),matched=count(matched),matchedFrames=count(matched.any(0)),
                otherScenes=count(neutral[:,1:]),rows=rows)
    return dict(sources=data['sources'],resolution=n,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','raised','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    parser.add_argument('--resolution',type=int,default=32,choices=[32,64])
    args = parser.parse_args()
    result = summarize(measure(args.original,args.raised,args.resolution))
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
