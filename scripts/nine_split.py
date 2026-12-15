"""Replay the front and back split and the 30 mm comparison without retaining poses."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
import json
import subprocess
from time import monotonic

from scripts import nine_front as front, nine_sweep as sweep

ROOT,read,require = front.ROOT,front.read,front.require
motion,first,second = sweep.motion,sweep.first,sweep.second
JS = 'scripts/nine_split.js'
CACHE = ROOT/'tmp/nine-split-cache'


def sources():
    # Pin every runtime dependency without rerunning the independent balance study.
    pin = read(front.OUTPUT)['sources']
    paths = [JS,'scripts/nine_split.py',front.OUTPUT]
    current = {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in [*pin,*paths]}
    require(all(current[k]==v for k,v in pin.items()),'Changed split inputs')
    return current


def controls():
    labels = ['stand']+[q['id'] for q in read('project/rig-poses.json')['poses']]
    def check(key):
        name,n = key
        payload = json.dumps(dict(id=name,n=n,control=True))
        result = json.loads(subprocess.check_output(['node',JS],input=payload,text=True,cwd=ROOT,timeout=60))
        require(result['count']==len(labels)==17,'Missing control poses')
        pairs = []
        for i,base,extra in result['hits']:
            require(base==dict(body=[],harness=[]),'Changed split reference')
            pairs.append(dict(shape=name,pose=labels[i],mesh=n,**extra))
        return pairs
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(check,product(motion.IDS,motion.GRIDS),timeout=120))
    expected = read(front.OUTPUT)['results'][1]
    require(expected['extraMm']==30 and expected['affected']==4 and
            [r for batch in rows for r in batch]==expected['witnesses'],'Changed front crossings')
    print('Recovered all original pose controls',flush=True)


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
                all(0<=j<result['count'] and set(a)==set(b)=={'body','harness'} for j,a,b in flags),'Invalid indices')
        return task,flags

    empty = dict(body=[],harness=[])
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
    sources()
    controls()
    sweep(sys.argv[1])
