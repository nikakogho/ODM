"""Can any single rise per survey model resolve all observed crossings?"""
import argparse
from collections import Counter
from hashlib import sha256
from math import ceil
import json
from pathlib import Path
from scripts import pack_challenge as prior, rig_coverage

ROOT,rise = prior.ROOT,prior.rise


def hashes():
    files = ('scripts/pack_adjustment.py','project/pack-challenge.json')
    return {**prior.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def variants(poses):
    return dict(original=[k for k in poses if not k.endswith('-four')],
                alternative=[k for k in poses if k.endswith('-four') or not k.startswith('01_02-')],
                both=list(poses))


def first(ranges):
    # Start at zero. If blocked, an open interval forbids every smaller
    # remaining value through to its right endpoint (exclusive).
    candidate = 0
    for _,low,high in sorted(ranges,key=lambda r:r[1]):
        if low>=candidate:
            break
        candidate = max(candidate,high)
        if candidate>rise.LIMIT:
            return None
    if rise.names(ranges,candidate):
        raise ValueError('Invalid selected point')
    return candidate


def describe(rows):
    lower = list(map(rise.minimum,rows))
    limits = [first(row) for row in rows]
    possible = [x for x in limits if x is not None]
    blocked = sum(any(l<0 and h>rise.LIMIT for _,l,h in row) for row in rows)
    if any(k<=rise.LIMIT and x is not None and x<k for k,x in zip(lower,limits,strict=True)):
        raise ValueError('Inconsistent lower result')
    height = min(ceil(max(lower)),rise.LIMIT)
    return dict(n=len(rows),thresholdMm=round(max(lower),6),firstMm=height,
            below=rise.measure(rows,height-1)['lower'],atFirst=rise.measure(rows,height),
            atHighest=rise.measure(rows,rise.LIMIT),alwaysOnePair=blocked,
            noSharedHeight=limits.count(None),solved=len(possible),
            regained=sum(x is not None and bool(rise.names(v,rise.LIMIT))
                         for x,v in zip(limits,rows,strict=True)),
            choicesNeeded=dict(sorted(Counter('zero' if x==0 else 'throughHalf' if x<=rise.LIMIT/2
                                          else 'aboveHalf' for x in possible).items())))


def summarize(data):
    expected = json.loads((ROOT/'project/pack-challenge.json').read_bytes())
    if prior.summarize(data)!=expected:
        raise ValueError('Changed study')
    original,challenge = data
    survey = rise.run.height_trials.source.survey()
    weights = [p['mass'] for p in survey]
    poses = {n:{**{k:original[2][n][k] for k in rise.run.SURVEY},**grid['survey']}
             for n,grid in challenge[1].items()}
    out = dict(sources=hashes(),estimates={})
    for label,keys in variants(poses['28']).items():
        groups = [grid[k] for grid in poses.values() for k in keys]
        rows = prior.pooled(groups)
        result = out['estimates'][label] = describe(rows)
        if label!='both' and result['atHighest']!=expected['cases']['139.3'][
                'joint' if label=='original' else 'four']:
            raise ValueError('Changed control')
        result['byMotion'] = {mode:describe([[v for group in records for v in group[mode]]
                                          for records in zip(*groups,strict=True)]) for mode in rise.MODES}
        bands = result['bands'] = []
        for a,b in rig_coverage.BANDS:
            subset = [v for w,v in zip(weights,rows,strict=True) if a<=w<=b]
            bands.append(dict(minKg=a/10,maxKg=b/10,n=len(subset),
                noSharedHeight=sum(first(v) is None for v in subset),
                lowerAt127=sum(rise.minimum(v)>127 for v in subset)))
        if sum(v['n'] for v in bands)!=len(rows):
            raise ValueError('Unassigned records')
    return out


def report():
    before = hashes()
    result = summarize((rise.run.compute(),prior.run.compute()))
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
