"""Measure arm proximity in the retained movement comparison. Keep detailed traces local."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import bent_support as b

ROOT,READ,w = b.ROOT,b.READ,b.w
JS = 'scripts/arm_gaps.js'
OPTION = 10


def sources():
    if READ(b.OUTPUT)['sources']!=b.sources() or READ(b.mesh.OUTPUT)['sources']!=b.mesh.sources():
        raise ValueError('Changed geometry sources')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [b.OUTPUT,JS,'scripts/arm_gaps.py']}


def sample(original,raised):
    rows,_,meta,_ = b.mesh.pairs(original,raised)
    points = {}
    for name in w.rig.source.PLAN['files']:
        p,indices,_ = w.study.load(name)
        for j,i in enumerate(indices):
            points[name,int(i)] = {side:[p[side+k][j].tolist() for k in ('SHO','ELB','UPA')]
                                   for side in 'LR'}
    times = {k:list(zip(v[0].tolist(),v[1].tolist(),strict=True)) for k,v in meta.items()}
    lookup = {k:iter(v) for k,v in times.items()}
    for row in rows:
        row['cases'] = {k:row['cases'][k+'a'] for k in times if k in row['cases']}
        frame, = {next(lookup[k]) for k in row['cases']}
        row['markers'] = points[frame]
    if any(list(v) for v in lookup.values()):
        raise ValueError('Missing clock entries')
    return rows,times


def measure(original,raised,resolution):
    identity = sources()
    rows,times = sample(original,raised)
    payload = dict(rows=rows,setting=b.OPTIONS[OPTION],resolution=resolution)
    table = json.loads(subprocess.check_output(['node',JS],text=True,cwd=ROOT,
                       input=json.dumps(payload,allow_nan=False)))
    if identity!=sources():
        raise ValueError('Source changed during comparison')
    return dict(sources=identity,option=OPTION,resolution=resolution,times=times,table=table)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ['original','raised','output']:
        parser.add_argument('--'+key,required=True,type=Path)
    parser.add_argument('--resolution',default=32,type=int,choices=[32,64])
    args = parser.parse_args()
    result = measure(args.original,args.raised,args.resolution)
    with args.output.open('x',encoding='utf-8') as fp:
        json.dump(result,fp,allow_nan=False)
