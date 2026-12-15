"""Replay unchanged and shifted equipment on identical poses with bounded checkpoints."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
import subprocess
from time import monotonic

from scripts import nine_recheck as check

ROOT,read,require = check.ROOT,check.read,check.require
motion,first,second = check.motion,check.first,check.second
JS = 'scripts/nine_sweep.js'
CACHE = ROOT/'tmp/nine-sweep-cache'


def sources():
    pin = check.sources()
    require(pin==read(check.OUTPUT)['sources'],'Changed selected cases')
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
                     for k in (JS,'scripts/nine_sweep.py',check.OUTPUT)}}


def evaluate(poses):
    start = monotonic()
    pin = sources()
    digest = first.batches.digest
    stamp = digest(pin)
    CACHE.mkdir(exist_ok=True,parents=True)
    chunks = list(range(0,len(poses),420))
    def run(task):
        i,n,name = task
        payload = dict(id=name,n=n,frames=poses[i:i+420])
        token = digest([stamp,i,payload])
        path = CACHE/(token+'.json')
        if path.exists():
            row = json.loads(path.read_bytes())
            result = row['result']
            require(row['digest']==digest([token,result]),'Damaged checkpoint')
        else:
            remaining = 590-(monotonic()-start)
            if remaining<=0:
                raise TimeoutError('Replay budget exhausted')
            raw = subprocess.check_output(['node',JS],cwd=ROOT,input=json.dumps(payload,allow_nan=False),
                                          text=True,timeout=min(remaining,160))
            result = json.loads(raw)
            tmp = path.with_suffix('.part')
            tmp.write_text(json.dumps(dict(result=result,digest=digest([token,result]))),encoding='utf8')
            tmp.replace(path)
        require(result['count']==len(payload['frames']),'Short replay')
        flags = result['hits']
        require(len({j for j,_,_ in flags})==len(flags) and
                all(0<=j<result['count'] and len(a)==len(b)==2 for j,a,b in flags),'Invalid indices')
        return task,flags

    empty = [dict(body=[],harness=[]) for _ in motion.MODES]
    data = [{key:[empty]*len(poses) for key in product(motion.IDS,motion.GRIDS)} for _ in range(2)]
    tasks = list(product(chunks,motion.GRIDS,motion.IDS))
    with ThreadPoolExecutor(max_workers=14) as pool:
        for j,((offset,n,name),flags) in enumerate(pool.map(run,tasks),1):
            for index,old,new in flags:
                data[0][name,n][offset+index] = old
                data[1][name,n][offset+index] = new
            if j%26==0:
                print(f'{j} of {len(tasks)} batches, {monotonic()-start:.1f}s',flush=True)
    require(pin==sources(),'Changed sources')
    return data


def sweep(clip):
    if clip=='first':
        return evaluate(first.batches.frames()[-1])
    if clip=='second':
        return evaluate(second.inputs()[2])
    raise ValueError('Unknown recording')


if __name__=='__main__':
    import sys
    sweep(sys.argv[1])
