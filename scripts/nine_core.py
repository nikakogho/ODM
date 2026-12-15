"""Bound corner effects by replaying all original split hits with inscribed brake proxies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_replay as replay

ROOT,read,require,run = replay.ROOT,replay.read,replay.require,replay.run
JS = 'scripts/nine_core.js'
OUTPUT = 'project/nine-core.json'


def sources():
    pin = replay.sources()
    require(pin==read(replay.OUTPUT)['sources'],'Changed front replay')
    files = [JS,'scripts/nine_core.py',replay.OUTPUT]
    return {**pin,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def replay_hits(poses):
    old,_ = run.evaluate(poses)
    def worker(key):
        name,n = key
        indices = [i for i,r in enumerate(old[key]) if any(r.values())]
        result = [dict(body=[],harness=[])]*len(poses)
        if indices:
            payload = dict(id=name,n=n,frames=[poses[i] for i in indices])
            actual = json.loads(subprocess.check_output(['node',JS],input=json.dumps(payload,allow_nan=False),
                                                        text=True,cwd=ROOT,timeout=120))
            for i,(before,after) in zip(indices,actual,strict=True):
                require(before==old[key][i],'Lost original crossing')
                for kind in ('body','harness'):
                    require(all(v in before[kind] for v in after[kind]) and
                            [v for v in before[kind] if v[0]==4]==[v for v in after[kind] if v[0]==4],
                            'Check nesting or unchanged battery')
                result[i] = after
        return key,result
    with ThreadPoolExecutor(max_workers=10) as pool:
        return old,dict(pool.map(worker,old,timeout=300))


def report():
    pin = sources()
    times,other,_,_,poses = run.first.batches.frames()
    prior = read(replay.OUTPUT)['groups']
    pair = replay_hits(poses)
    groups = dict(firstPaired=replay.compare(pair,times,[0,len(times)]),
                  firstSingle=replay.compare(pair,other,[2*len(times)]))
    _,indices,second,_ = run.second.inputs()
    groups['secondSingle'] = replay.compare(replay_hits(second),indices,[0])
    rows = {}
    for key,row in groups.items():
        require(row['split']==prior[key]['split'] and row['added']==0,'Lost baseline')
        small = row['extra']
        rows[key] = dict(original=row['split']['any']['drawings'],retained=row['still'],
                         unresolved=row['cleared'],brakeCore=small['onlyBrakes']+small['both'],
                         battery=small['onlyPower']+small['both'],inner=small)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,groups=rows,actualClearance=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
