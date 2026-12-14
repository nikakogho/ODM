"""Check all complete recorded times, the old sampling mask and the intervening frames separately."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import frame_trials as run

ROOT = run.ROOT
KEYS = ('viewer','centre','bottom')
MODES = ('pivot','trunk')


def hashes():
    return {**run.hashes(),'scripts/pack_frames.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def counts(rows):
    freq = Counter(name for row in rows for name in set(row))
    return dict(any=sum(map(bool,rows)),byName=dict(sorted(freq.items())))


def summary(rows):
    out = dict(n=len(rows))
    for m in MODES:
        out[m] = {k:counts([r[m][i] for r in rows]) for i,k in enumerate(KEYS)}
        out[m]['newAtBottom'] = sum(bool(r[m][2]) and not r[m][1] for r in rows)
        out[m]['newPair'] = sum(bool(set(r[m][2])-set(r[m][1])) for r in rows)
    out['both'] = {k:sum(bool(r['pivot'][i]) and bool(r['trunk'][i]) for r in rows)
                   for i,k in enumerate(KEYS)}
    return out


def sequences(series):
    # Never bridge missing marker samples, clip boundaries or different builds.
    episodes = []
    for group in series:
        last = None
        for clip,frame,hit in group:
            if not hit:
                last = None
                continue
            if last!=(clip,frame-1):
                episodes.append([0,False])
            episodes[-1][0] += 1
            episodes[-1][1] |= frame%12==0
            last = (clip,frame)
    return dict(n=len(episodes),missed=sum(not v for _,v in episodes),longest=max([n for n,_ in episodes] or [0]))


def summarize(data):
    before,schedule,tags,grids = data
    if before!=run.hashes() or len(tags)!=7910 or len({(c,i) for c,i in tags})!=7910:
        raise ValueError('Changed inputs')
    for clip,v in schedule.items():
        if any(sum(c==clip and (i%12==0)==sample for c,i in tags)!=v[field]
               for sample,field in [(True,'scheduled'),(False,'between')]):
            raise ValueError('Changed schedule')
    prior = json.loads((ROOT/'project/pack-height.json').read_bytes())['grids']
    small = json.loads((ROOT/'project/pack-motion.json').read_bytes())['grids']
    ids = [p['id'] for p in json.loads(run.original.PROFILES.read_bytes())['profiles']]
    out = dict(sources=hashes(),schedule=schedule,grids={},sampling={})
    for n in ('28','56'):
        grid = grids[n]
        if list(grid)!=ids or any(len(grid[k])!=7910 for k in ids):
            raise ValueError('Missing rows')
        rows = [(c,i,r) for group in grid.values() for (c,i),r in zip(tags,group,strict=True)]
        result = out['grids'][n] = dict(all=summary([r for _,_,r in rows]),
            sampled=summary([r for _,i,r in rows if i%12==0]),between=summary([r for _,i,r in rows if i%12]),
            byClip={clip:summary([r for c,_,r in rows if c==clip]) for clip in schedule},
            byBuild={k:summary(grid[k]) for k in ids},sequences={})
        for mode in MODES:
            result['sequences'][mode] = {}
            for j,key in enumerate(KEYS):
                ref = small[n]['recorded'][mode]['viewer'] if key=='viewer' else prior[n]['recorded'][mode]['turned'][key]
                if result['sampled'][mode][key]!={k:ref[k] for k in ('any','byName')}:
                    raise ValueError('Changed control '+mode+' '+key)
                result['sequences'][mode][key] = sequences(
                    ([(c,i,r[mode][j]) for (c,i),r in zip(tags,group,strict=True)] for group in grid.values()))
    for mode in MODES:
        out['sampling'][mode] = {}
        for j,key in enumerate(KEYS):
            flags = [{(k,i) for k,group in grids[n].items() for i,r in enumerate(group) if r[mode][j]}
                     for n in ('28','56')]
            a,b = flags
            out['sampling'][mode][key] = dict(coarseOnly=len(a-b),fineOnly=len(b-a),both=len(a&b))
    return out


def report():
    before = hashes()
    result = summarize(run.compute())
    if hashes()!=before:
        raise ValueError('Changed sources')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
