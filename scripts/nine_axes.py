"""Sensitivity to the fourth waist marker at shared scheduled times and earlier misses."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_motion as motion

ROOT, read, require = motion.ROOT, motion.read, motion.require
OUTPUT = 'project/nine-axes.json'


def sources():
    require(motion.sources()==read(motion.OUTPUT)['sources'],'Stale recording comparison')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in ('scripts/nine_axes.py',motion.OUTPUT)}


def compare(data,size,subset):
    before,after = (motion.summarize(data,[i+offset for i in subset]) for offset in (0,size))
    paired = {}
    for j,name in enumerate(motion.MODES):
        paired[name] = {}
        for n in motion.GRIDS:
            def flags(offset):
                return {(k,i) for k in motion.IDS for i in subset
                        if any(data[k,n][i+offset][j].values())}
            a,b = flags(0),flags(size)
            paired[name][str(n)] = dict(kept=len(a&b),removed=len(a-b),added=len(b-a))
    return dict(original=before,alternative=after,paired=paired)


def report():
    pin = sources()
    indices,poses,_,_ = motion.markers.paired()
    source = read('project/pack-markers.json')
    require(len(indices)==source['kept']==3224 and len(poses)==len(indices)*2,'Changed marker coverage')
    events = source['grids']['28']['events']
    positions = {int(ix):i for i,ix in enumerate(indices)}
    missed = [positions[e['index']] for e in events]
    sample = [i for i,ix in enumerate(indices) if ix%12==0]
    require(not set(sample)&set(missed) and len(missed)==3,'Changed selection')
    chosen = missed+sample
    frames = [poses[i+shift] for shift in (0,len(indices)) for i in chosen]
    controls = motion.replay(frames[len(chosen):len(chosen)+3],history=True)
    require(all(not any(v.values()) for rows in controls.values() for v in rows),'Lost marker control')
    data = motion.replay(frames,paired=False)
    prior = compare(data,len(chosen),range(3))
    require(prior['original']==read(motion.OUTPUT)['missed'],'Lost original events')
    scheduled = compare(data,len(chosen),range(3,len(chosen)))
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,clip=source['clip'],missed=prior,scheduled=scheduled,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    output = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(output+'\n')
