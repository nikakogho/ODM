"""Count paired split-layout conflicts. A drawing is one shape at one raw instant."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from scripts import nine_split as run

ROOT,read,require = run.ROOT,run.read,run.require
OUTPUT = 'project/nine-replay.json'
IDS,GRIDS = run.motion.IDS,run.motion.GRIDS
POSITIONS = ('split','extra')


def sources():
    return {**run.sources(),'scripts/nine_replay.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def flags(data,indices,offsets):
    channels = {}
    require(len(offsets) in (1,2) and len(set(indices))==len(indices),'Check pairing')
    for (j,off),n in product(enumerate(offsets),GRIDS):
        hits = {}
        for p in IDS:
            rows = data[p,n]
            for i,t in enumerate(indices):
                parts = run.first.pairs(rows[off+i])
                if parts:
                    hits[p,t] = parts
        channels[f'{j+3} markers / {n}'] = hits
    return channels


def summarize(channels):
    sets = [set(c) for c in channels.values()]
    affected = set.union(*sets)
    common = set.intersection(*sets)
    pairs,shared,boxes = Counter(),Counter(),Counter()
    classes = Counter()
    for item in affected:
        observations = [c.get(item,set()) for c in channels.values()]
        union = set.union(*observations)
        pairs.update(f'{i} / {part}' for i,part in union)
        shared.update(f'{i} / {part}' for i,part in set.intersection(*observations))
        touched = {i for i,part in union}
        boxes.update(touched)
        if touched-{4,7,8}:
            raise ValueError('Unexpected rear hit on unchanged boxes')
        group = ('both' if len(touched)>1 else 'power') if 4 in touched else 'brakes'
        classes[group]+=1
    totals = run.first.tally(affected)
    return dict(any=totals,every=len(common),channels={k:len(v) for k,v in channels.items()},
                boxes={str(i):boxes[i] for i in (4,7,8)},
                onlyPower=classes['power'],onlyBrakes=classes['brakes'],both=classes['both'],
                pairs=dict(sorted(pairs.items())),samePairs=dict(sorted(shared.items())))


def compare(data,indices,offsets):
    results = dict(times=len(indices),drawings=len(indices)*len(IDS))
    keys = []
    for k,rows in zip(POSITIONS,data,strict=True):
        observations = flags(rows,indices,offsets)
        results[k] = summarize(observations)
        keys.append(set.union(*(set(v) for v in observations.values())))
    a,b = keys
    results.update(still=len(a&b),cleared=len(a-b),added=len(b-a))
    return results


def one():
    times,other,_,_,poses = run.first.batches.frames()
    n = len(times)
    require(len(poses)==2*n+len(other) and n==3224 and len(other)==504 and
            not set(times)&set(other),'Changed first recording coverage')
    data = run.evaluate(poses)
    return dict(firstPaired=compare(data,times,[0,n]),firstSingle=compare(data,other,[2*n]))


def two():
    _,times,poses,_ = run.second.inputs()
    require(len(times)==len(poses)==4182,'Changed second recording coverage')
    return dict(secondSingle=compare(run.evaluate(poses),times,[0]))


def report():
    pin = sources()
    run.controls()
    groups = one()
    groups.update(two())
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,groups=groups,excluded=[618,116],loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
