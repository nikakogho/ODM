"""Compare all previously drawn bends across both clips with a fixed pelvic registration."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import arm_gap_report as prior

ROOT,READ,b = prior.ROOT,prior.READ,prior.a.b
OUTPUT = 'project/fixed-bends.json'
JS = 'scripts/fixed_bends.js'


def sources():
    if READ(prior.OUTPUT)['sources']!=prior.sources():
        raise ValueError('Changed input')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [prior.OUTPUT,'scripts/fixed_bends.py',JS]}


def summarize(flags,kg,times,n):
    hit = flags!=0
    labels = np.array([k for k,_ in times])
    if flags.shape!=(13,len(times),len(b.OPTIONS)):
        raise ValueError('Incomplete grid')
    results = []
    for i,q in enumerate(b.OPTIONS):
        x,y = flags[:,:,i],hit[:,:,i]
        results.append(dict(**q,hits=int(y.sum()),frames=int(y.any(0).sum()),profiles=int(y.any(1).sum()),
            segments=[int(((x&v)!=0).sum()) for v in [1,2,4]],
            clips={k:int(y[:,labels==k].sum()) for k in sorted(set(labels))}))
    before = READ(prior.OUTPUT)['cases'][str(n)][kg]['local']
    control = results[prior.a.OPTION]
    reference = flags[:,:,prior.a.OPTION]
    if (control['hits']!=before['hits'] or control['frames']!=before['distinct'] or
            control['segments'][0]!=before['segments'][0] or int(((reference&6)!=0).sum())!=before['segments'][1]):
        raise ValueError('Original arm paths changed')
    return dict(rows=results,scenes=int(hit[:,:,0].size),frames=len(times),
        byShape=int(hit.sum(1).min(1).sum()),byFrame=int(hit.all(2).sum()),
        everyLast=int(((flags&4)!=0).all(2).sum()),best=int(hit.sum((0,1)).argmin()))


def report(original,raised,resolution):
    identity = sources()
    rows,times,standing = prior.replay.samples(original,raised)
    payload = dict(standing=standing,options=b.OPTIONS,resolution=resolution,
                   rows=[{k:r[k] for k in ['pose','hands','changes']} for r in rows])
    data = json.loads(subprocess.check_output(['node',JS],text=True,cwd=ROOT,
                      input=json.dumps(payload,allow_nan=False)))
    cases = {kg:summarize(arr,kg,times,resolution) for kg,arr in
             zip(standing,np.split(np.array(list(data.values()),dtype=np.uint8),2,axis=2),strict=True)}
    if sources()!=identity:
        raise ValueError('Sources changed')
    return dict(sources=identity,resolution=resolution,cases=cases)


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
