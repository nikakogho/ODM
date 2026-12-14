"""Invert the one-axis second-moment condition without assuming a gear fraction."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scripts import segment_depth as depth

ROOT = depth.ROOT


def hashes():
    return {**depth.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/segment_limit.py','project/segment-depth.json')}}


def needed(group,variance,distance,spread):
    # u is the other upper mass. At equality,
    # variance*u^2 + group*(variance - spread - distance^2)*u - group^2*distance^2 = 0.
    if group<=0 or variance<=0 or np.any(distance<=0) or np.any(spread<0):
        raise ValueError('Check mass and geometry')
    v = distance**2+spread-variance
    return group*(v+np.sqrt(v**2+4*variance*distance**2))/(2*variance)


def report():
    before = hashes()
    previous = json.loads((ROOT/'project/segment-depth.json').read_bytes())
    ledger = json.loads((ROOT/'project/segment-inventory.json').read_bytes())
    if previous['sources']!=depth.hashes() or previous['profiles']!=depth.geometry():
        raise ValueError('Changed model')
    variance = depth.depth_variance(previous['upperRadiiM'])*1e6
    group,centres,spreads = depth.placements()
    other = ledger['equipmentKg']-group
    out = dict(sources=before,rows=[])
    for gap in depth.GAPS:
        # Use the shortest distance over all 13 builds and both origin choices.
        middle = min(p[k] for p in previous['profiles'] for k in ('hip','waist'))+gap
        distance = middle-centres
        limits = needed(group,variance,distance,spreads)
        loose = needed(group,variance,distance,0)
        if np.any(loose>limits) or not np.allclose(
                [depth.available(u+group,group,variance,s) for u,s in zip(limits,spreads,strict=True)],distance**2,atol=1e-6,rtol=0):
            raise ValueError('Mass inversion failed')
        row = dict(gapMm=gap,minimumOtherUpperKg=round(float(limits.min()),6),
                   pointEntriesKg=round(float(loose.min()),6),people=[])
        for kg in depth.PEOPLE:
            free = (1-previous['personLower'])*kg+other
            remaining = free-limits
            maximum = float(remaining.max())
            row['people'].append(dict(personKg=kg,anySplitCount=int(np.sum(remaining>=0)),
                maximumLowerKg=round(maximum,6) if maximum>=0 else None,
                maximumLowerFraction=round(maximum/ledger['equipmentKg'],9) if maximum>=0 else None,
                shortfallKg=round(max(0,-maximum),6),
                pointEntriesAny=bool(free>=loose.min())))
        out['rows'].append(row)
    if before!=hashes():
        raise ValueError('Changed inputs')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
