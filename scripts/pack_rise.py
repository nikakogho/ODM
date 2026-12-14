"""Compare vertical shifts of the deep pair across the full replay and three survey poses."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import ceil, isfinite
from pathlib import Path
from scripts import rise_trials as run, pack_frames, pack_height

ROOT = run.ROOT
LIMIT = 139.3
LOW = {'L thigh','R thigh','L thigh band','R thigh band','Pelvis'}
MODES = pack_frames.MODES


def hashes():
    return {**run.hashes(),'scripts/pack_rise.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def names(ranges,rise):
    return {k for k,l,h in ranges if l<rise<h}


def minimum(ranges):
    # Prove a single lower threshold is meaningful on this sweep before using it.
    end = 0
    for k,l,h in ranges:
        if not isfinite(l) or not isfinite(h) or h<=0 or l>=LIMIT or l>=h:
            raise ValueError('Bad interval')
        if k in LOW:
            if l>=0 or h>LIMIT:
                raise ValueError('Lower overlap is not an initial interval')
            end = max(end,h)
    return end


def measure(rows,rise):
    hit = [names(row,rise) for row in rows]
    return dict(any=sum(map(bool,hit)),lower=sum(bool(v&LOW) for v in hit),
                byName=dict(sorted(Counter(k for v in hit for k in v).items())))


def check_control(rows,expected,h):
    result = measure(rows,h)
    if any(result[k]!=expected[k] for k in ('any','byName')):
        raise ValueError('Changed control at '+str(h)+' '+str(result))


def review(data):
    before,tags,grids = data
    if before!=run.hashes() or len(tags)!=7910 or len({tuple(t) for t in tags})!=7910:
        raise ValueError('Changed frames')
    controls = json.loads((ROOT/'project/pack-height.json').read_bytes())
    full = json.loads((ROOT/'project/pack-frames.json').read_bytes())
    if controls['sources']!=pack_height.hashes() or full['sources']!=pack_frames.hashes():
        raise ValueError('Stale prior reports')
    if set(grids)!={'28','56'}:
        raise ValueError('Missing grids')
    output = {}
    for grid,groups in grids.items():
        if set(groups)!={*run.SURVEY,'recorded'}:
            raise ValueError('Missing poses')
        for pose,rows in groups.items():
            recorded = pose=='recorded'
            if len(rows)!=(102830 if recorded else 5428):
                raise ValueError('Incomplete group')
            for mode in MODES:
                subset = {i:r[mode] for i,r in enumerate(rows) if r[mode]}
                for v in subset.values():
                    minimum(v)
                sampled = [v for i,v in subset.items() if not recorded or tags[i%len(tags)][1]%12==0]
                prior = controls['grids'][grid][pose][mode]['turned']
                for k,h in [('centre',0),('half',LIMIT/2),('bottom',LIMIT)]:
                    check_control(sampled,prior[k],h)
                    if recorded and k!='half':
                        check_control(subset.values(),full['grids'][grid]['all'][mode][k],h)
                output[grid,pose,mode] = subset
    return output


def summarize(data):
    groups = review(data)
    offset = json.loads((ROOT/'project/pack-offset.json').read_bytes())
    if offset['sources']!=run.pack_offset.hashes() or abs(offset['localMm']['rise']-LIMIT)>1e-6:
        raise ValueError('Stale mass control')
    limits = {key:max(map(minimum,rows.values()),default=0) for key,rows in groups.items()}
    exact = max(limits.values())
    selected = min(ceil(exact),LIMIT)
    steps = sorted({*range(0,140,10),LIMIT/2,selected-1,selected,LIMIT})
    out = dict(sources=hashes(),thresholdMm=round(exact,6),firstMm=selected,grids={},
               standingMm={k:round(v['fraction']*selected,5) for k,v in offset['standing'].items()})
    for (grid,pose,mode),rows in groups.items():
        group = out['grids'].setdefault(grid,{}).setdefault(pose,{})
        current = {i:names(v,selected) for i,v in rows.items()}
        high = {i:names(v,LIMIT) for i,v in rows.items()}
        new = [v-high[i] for i,v in current.items() if v-high[i]]
        group[mode] = dict(thresholdMm=round(limits[grid,pose,mode],6),
            addedVsHighest=sum(bool(v) and not high[i] for i,v in current.items()),
            newNamesVsHighest=dict(sorted(Counter(k for v in new for k in v).items())),
            cases={str(r):measure(rows.values(),r) for r in steps})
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
