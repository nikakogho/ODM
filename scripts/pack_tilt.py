"""Compare rigid tilt samples, translation ranges and a conservative rotation envelope."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import ceil, isfinite
from pathlib import Path
from scripts import tilt_trials as trials

ROOT = trials.ROOT
AXES = ('pitch','yaw','roll')
ANGLES = ('-2','-0.5','0.5','2')
KEYS = ('control','slide1','slide5','bound')
MODES = ('pivot','trunk')


def hashes():
    return {**trials.hashes(),'scripts/pack_tilt.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def merge(target,row):
    for key,values in row.items():
        if key=='turns':
            for case,names in values.items():
                if case not in {k+d for k in AXES for d in ANGLES}:
                    raise ValueError('Unexpected turn')
                target.setdefault(case,set()).update(names)
        else:
            if key not in KEYS:
                raise ValueError('Unknown motion')
            limits = target.setdefault(key,{})
            for name,v in values.items():
                if not isfinite(v) or not 0<v<=139.3:
                    raise ValueError('Depth range')
                limits[name] = max(limits.get(name,0),v)


def joint(groups,mode=None):
    pooled = {}
    n = len(groups[0])
    for group in groups:
        if len(group)!=n:
            raise ValueError('Missing rows')
        for i,row in enumerate(group):
            if set(row)!=set(MODES):
                raise ValueError('Missing motion')
            for key,values in row.items():
                if values and (not mode or key==mode):
                    merge(pooled.setdefault(i,{}),values)
    return n,pooled


def summary(rows):
    return dict(any=sum(map(bool,rows)),byName=dict(sorted(Counter(k for v in rows for k in v).items())))


def flags(row,key,mm):
    return {name for name,v in row.get(key,{}).items() if v>mm}


def measure(n,pooled,prior):
    rows = list(pooled.values())
    if n!=prior['n']:
        raise ValueError('Changed sample')
    for d,result in prior['cases'].items():
        if summary([flags(row,'control',int(d)) for row in rows])!={k:result[k] for k in ('any','byName')}:
            raise ValueError('Changed control at '+d)
    out = dict(n=n,turns={},shifts={})
    for axis in AXES:
        out['turns'][axis] = {d:summary([row.get(axis+d,set()) for row in rows]) for d in ANGLES}
    for d in ('0.5','2'):
        out['turns']['either'+d] = summary([set().union(*(row.get(a+s+d,set()) for a in AXES for s in ('','-')))
                                           for row in rows])
    for k in KEYS:
        ends = {}
        for row in rows:
            for name,v in row.get(k,{}).items():
                ends[name] = max(ends.get(name,0),v)
        limit = max(ends.values(),default=0)
        out['shifts'][k] = dict(thresholdMm=round(limit,6),firstMm=ceil(limit),
            byNameMm={a:round(v,6) for a,v in sorted(ends.items())},
            at11=summary([flags(row,k,11) for row in rows]))
    # An expanded axis-aligned box must cover every inner sweep for each part.
    for row in rows:
        for a,b in zip(KEYS,KEYS[1:]):
            if any(v>row[b].get(k,0)+1e-6 for k,v in row.get(a,{}).items()):
                raise ValueError('Inconsistent envelope')
        for name,v in row.items():
            if name not in KEYS and not v<=flags(row,'bound',11):
                raise ValueError('Turn outside envelope')
    return out


def read_control():
    prior = json.loads((ROOT/'project/pack-rear.json').read_bytes())
    if prior['sources']!=trials.pack_rear.hashes() or prior['firstMm']!=11:
        raise ValueError('Changed position')
    return prior


def survey(data):
    before,grids = data
    if before!=trials.hashes() or set(grids)!={'28','56'}:
        raise ValueError('Changed survey')
    prior = read_control()
    out = {}
    expected = set(json.loads((ROOT/'project/pack-challenge.json').read_bytes())['poses'])|{'standing','left-bent','step'}
    if any(set(g)!=expected for g in grids.values()):
        raise ValueError('Missing pose')
    for label,keys in trials.pack_rear.adjust.variants(grids['28']).items():
        groups = [grid[k] for grid in grids.values() for k in keys]
        control = prior['survey'][label]
        result = out[label] = measure(*joint(groups),control)
        result['byMotion'] = {m:measure(*joint(groups,m),control['byMotion'][m]) for m in MODES}
    return out


def summarize(data):
    study = survey(data[0])
    before,grids = data[1]
    if before!=trials.hashes() or set(grids)!={'28','56'}:
        raise ValueError('Incomplete replay')
    prior = read_control()
    replay = {n:{m:measure(*joint([rows],m),prior['recorded'][n][m]) for m in MODES} for n,rows in grids.items()}
    ledger = json.loads((ROOT/'project/pack-offset.json').read_bytes())
    sources = [study['both']]+[row for g in replay.values() for row in g.values()]
    thresholds = {}
    for k in KEYS:
        mm = max(row['shifts'][k]['firstMm'] for row in sources)
        thresholds[k] = dict(firstMm=mm,
            standingRearMm={w:round(row['fraction']*mm,5) for w,row in ledger['standing'].items()})
    return dict(sources=hashes(),survey=study,recorded=replay,comparison=thresholds)


def report():
    before = hashes()
    result = summarize((trials.survey(),trials.replay()))
    if before!=hashes():
        raise ValueError('Changed inputs')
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
