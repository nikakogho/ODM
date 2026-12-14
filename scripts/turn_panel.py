"""Screen every sampled left turn for new hip and band pairs. Save counts only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import turn_check as control

ROOT, JS = control.ROOT, Path(__file__).with_suffix('.js')


def hashes():
    names = ('scripts/turn_panel.js','scripts/turn_panel.py','project/turn-check.json')
    return {**control.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def pairs(row,n,mode):
    a,b = (set(row[n][k][mode]) for k in ('before','after'))
    return a,b


def gained(row,n,mode):
    a,b = pairs(row,n,mode)
    return b-a


def all_gained(row):
    return set.intersection(*(gained(row,n,m) for n in control.GRIDS for m in control.MODES))


def names(groups):
    return dict(sorted(Counter(v for row in groups for v in row).items()))


def summary(rows):
    result = dict(n=len(rows))
    for n in control.GRIDS:
        grid = result[n] = {}
        for mode in control.MODES:
            before,after = zip(*(pairs(r,n,mode) for _,_,r in rows),strict=True)
            new = [b-a for a,b in zip(before,after,strict=True)]
            lost = [a-b for a,b in zip(before,after,strict=True)]
            grid[mode] = dict(before=sum(map(bool,before)),after=sum(map(bool,after)),
                added=sum(bool(b) and not a for a,b in zip(before,after,strict=True)),
                cleared=sum(bool(a) and not b for a,b in zip(before,after,strict=True)),
                gained=names(new),lost=names(lost),newPairs=sum(map(bool,new)),
                newBuilds=len({i for (i,_,_),v in zip(rows,new,strict=True) if v}),
                newTimes=len({j for (_,j,_),v in zip(rows,new,strict=True) if v}))
    agreed = [(i,j,r,all_gained(r)) for i,j,r in rows if all_gained(r)]
    clear = [v for _,_,r,v in agreed if all(not r[n]['thighs'] for n in control.GRIDS)]
    result['persistent'] = dict(count=len(agreed),builds=len({i for i,_,_,_ in agreed}),
        times=len({j for _,j,_,_ in agreed}),pairs=names([v for _,_,_,v in agreed]),
        thighsApart=len(clear),clearPairs=names(clear))
    return result


def analyze(tasks,frames):
    parts = control.batches(tasks,'screen',frames,size=7,script=JS)
    if any(len(p)!=len(frames) for p in parts):
        raise ValueError('Incomplete frame set')
    return [(i,j,r) for i,p in enumerate(parts) for j,r in enumerate(p)]


def report():
    before = hashes()
    frames,indices,_ = control.recover()
    tasks = control.selected()
    data = analyze(tasks,frames)
    out = dict(sources=before,builds=len(tasks),times=len(frames),allTurns=summary(data),
        historical=summary([(i,j,r) for i,j,r in data if j in indices]),
        remaining=summary([(i,j,r) for i,j,r in data if j not in indices]),
        byClip={c:summary([(i,j,r) for i,j,r in data if frames[j]['clip']==c])
                for c in sorted({v['clip'] for v in frames})})
    old = json.loads((ROOT/'project/turn-check.json').read_bytes())['switched']
    for n in control.GRIDS:
        for m in control.MODES:
            for key in ('gained','lost'):
                ref = old[n][m]['pairs'][key]
                filtered = {k:v for k,v in ref.items() if k.split(' / ')[0].endswith((' hip',' thigh band'))}
                got = {k:v for k,v in out['historical'][n][m][key].items() if k!='Both bands'}
                if got!=filtered:
                    raise ValueError('Full-body control changed')
    if before!=hashes():
        raise ValueError('Changed sources')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
