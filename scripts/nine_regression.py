"""Check previous rows exactly before counting new intersections by shape and time."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from scripts import nine_sweep as sweep

ROOT,read,require = sweep.ROOT,sweep.read,sweep.require
first,second,motion,check = sweep.first,sweep.second,sweep.motion,sweep.check
OUTPUT = 'project/nine-regression.json'


def sources():
    return {**sweep.sources(),'scripts/nine_regression.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def compare(old,new,indices,offsets,previous):
    channels = ['three','four'][:len(offsets)]
    times = len(indices)
    require(len(set(indices))==times and len(channels)==len(offsets),'Invalid coverage')
    chosen = {p:[] for p in motion.IDS}
    raw = {}
    for p in motion.IDS:
        for i,t in enumerate(indices):
            if any(any(v.values()) for n,off in product(motion.GRIDS,offsets) for v in old[p,n][off+i]):
                chosen[p].append((t,i))
    def selected(data):
        return {(p,n):[data[p,n][off+i] for off in offsets for t,i in chosen[p]]
                for p,n in product(motion.IDS,motion.GRIDS)}
    recovered = check.compare(chosen,selected(old),selected(new),channels)
    require(recovered==previous,'Changed results for earlier conflicts')
    covered = {(p,t) for p,picks in chosen.items() for t,i in picks}
    shared = set()
    require(all(recovered[k]['back10']['cleared']==len(covered) for k in motion.MODES),
            'Old conflicts did not clear in both layouts')
    total = times*len(motion.IDS)
    require(len(covered)==previous['selected'],'Unpaired controls')
    for mode_id,mode in enumerate(motion.MODES):
        counts = {}
        flagged = set()
        for (waist,offset),n in product(zip(channels,offsets),motion.GRIDS):
            affected = set()
            pairs = Counter()
            for p in motion.IDS:
                for i,t in enumerate(indices):
                    if (p,t) in covered:
                        continue
                    row = new[p,n][offset+i][mode_id]
                    for kind in ('body','harness'):
                        for box,part in row[kind]:
                            affected.add((p,t))
                            pairs[f'{kind} / {box} / {part}']+=1
            counts[f'{waist}-{n}'] = dict(drawings=len(affected),pairs=dict(sorted(pairs.items())))
            flagged.update(affected)
        raw[mode] = dict(new=len(flagged),channels=counts)
        shared.update(flagged)
    return dict(times=times,drawings=total,original=len(covered),cleared=len(covered),
                previouslyClear=total-len(covered),newEither=len(shared),layouts=raw)


def one():
    common,missing,_,_,poses = first.batches.frames()
    old,new = sweep.evaluate(poses)
    kept,extra,original = first.batches.assemble()
    require(kept==common and extra==missing,'Reordered first recording')
    require(all(rows==[original[key][i] for i in range(len(poses))] for key,rows in old.items()),
            'Changed first recording baseline')
    saved = read(check.OUTPUT)
    return dict(firstPaired=compare(old,new,common,[0,len(common)],saved['firstPaired']),
                firstSingle=compare(old,new,missing,[2*len(common)],saved['firstSingle']))


def two():
    _,times,poses,_ = second.inputs()
    old,new = sweep.evaluate(poses)
    _,expected,prefix,original = second.assemble()
    require(expected==times,'Reordered second recording')
    require(all(rows==[original[key][prefix+i] for i in range(len(poses))] for key,rows in old.items()),
            'Changed second recording baseline')
    return dict(secondSingle=compare(old,new,times,[0],read(check.OUTPUT)['secondSingle']))


def report():
    pin = sources()
    result = one()
    result.update(two())
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,groups=result,incomplete={first.batches.CLIP:618,second.CLIP:116},
                loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
