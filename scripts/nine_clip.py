"""Compare equipment crossings on each complete frame of the first recording."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_batches as batches

motion, axes = batches.motion, batches.axes
ROOT, read, require = motion.ROOT, motion.read, motion.require
OUTPUT = 'project/nine-clip.json'


def sources():
    return {**batches.sources(),'scripts/nine_clip.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def pairs(row):
    return {(i,part) for kind in ('body','harness') for i,part in row[kind]}


def tally(hits):
    times = {i for p,i in hits}
    by_shape = Counter(p for p,i in hits)
    sampled = sum(i%12==0 for p,i in hits)
    starts = [(p,i) for p,i in hits if (p,i-1) not in hits]
    lengths = []
    missed = 0
    for p,i in starts:
        end = i+1
        while (p,end) in hits:
            end += 1
        lengths.append(end-i)
        missed += not any(j%12==0 for j in range(i,end))
    require(sum(lengths)==len(hits),'Non-contiguous run')
    return dict(drawings=len(hits),times=len(times),byShape=dict(sorted(by_shape.items())),
                sampled=sampled,between=len(hits)-sampled,runs=len(starts),missedRuns=missed,
                longest=max(lengths,default=0))


def compare(data,indices,offsets,ids):
    # Keys are raw recording indices. Never join across a gap in marker coverage.
    channels = [(n,shift) for n in motion.GRIDS for shift in offsets]
    result = {}
    all_flags = {}
    for j,k in enumerate(motion.MODES):
        flags = {channel:set() for channel in channels}
        matching,any_pair = Counter(),set()
        for name in ids:
            for pos,time in enumerate(indices):
                hits = []
                for n,shift in channels:
                    names = pairs(data[name,n][pos+shift][j])
                    if names:
                        flags[n,shift].add((name,time))
                    hits.append(names)
                shared = set.intersection(*hits)
                if shared:
                    any_pair.add((name,time))
                    matching.update(f'{i} / {part}' for i,part in shared)
        all_flags[k] = flags
        both = set.intersection(*flags.values())
        either = set.union(*flags.values())
        result[k] = dict(consistent=tally(both),any=tally(either),samePair=tally(any_pair),
                         pairs=dict(sorted(matching.items())))
        if len(offsets)==2:
            a,b = [set.intersection(*(flags[n,off] for n in motion.GRIDS)) for off in offsets]
            result[k].update(originalBoth=len(a),alternativeBoth=len(b),
                             originalOnly=len(a-b),alternativeOnly=len(b-a))
    a,b = [all_flags[k] for k in motion.MODES]
    result['joint'] = tally(set.intersection(*(a[c]&b[c] for c in channels)))
    for key,x,y in [('flatOnly',a,b),('stackOnly',b,a)]:
        diffs = [x[c]-y[c] for c in channels]
        result[key] = dict(consistent=tally(set.intersection(*diffs)),any=tally(set.union(*diffs)))
    return result


def report():
    pin = sources()
    common,missing,data = batches.assemble()
    size = len(common)
    matched = axes.compare(data,size,range(size))
    only = motion.summarize(data,range(2*size,2*size+len(missing)))
    matched['agreement'] = compare(data,common,[0,size],motion.IDS)
    only['agreement'] = compare(data,missing,[2*size],motion.IDS)
    require(len(common)+len(missing)+618==4346 and not set(common)&set(missing),'Overlapping groups')
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,clip=batches.CLIP,totalTimes=4346,incomplete=618,matched=matched,
                originalOnly=only,secondRecording=None,fitVerified=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
