"""Relaxed upper depth for a *common* layout using 1 mm occupied cells across three profiles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import cargo_layout as layout, flank_bounds as bounds

OUTPUT = 'project/cargo-space.json'


def hashes():
    return {**layout.hashes(),**bounds.maps.hashes(),**{k:sha256((layout.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/cargo_space.py','scripts/lateral_bounds.py','scripts/flank_bounds.py',
                      'project/flank-report.json')}}


def combined(folders):
    maps = {}
    union = None
    for profile,folder in zip(layout.IDS,folders,strict=True):
        grid,info = bounds.maps.load(folder,profile)
        if (info['sources']!=bounds.maps.hashes() or info['selection']!=17 or info['motion']!=7910
                or info['profile']!=profile):
            raise ValueError('Changed motion inputs')
        maps[profile] = info['maps']
        if union is None:
            union = grid
        else:
            union |= grid
    if maps['short']!=layout.read('project/flank-report.json')['maps']:
        raise ValueError('Unmatched short profile')
    return union,maps


def allowance(groups):
    values = []
    for i in (0,1):
        remaining = round(24-sum(v['kg'][i] for v in groups),8)
        if remaining<0:
            raise ValueError('Over allocated')
        best = sum(v['kg'][i]*v['maxZ'] for v in groups)
        values.append(dict(unassignedKg=remaining,bestMm=(best+350*remaining)/24))
    return values


def report(folders):
    before = hashes()
    mask,maps = combined(folders)
    prefix = bounds.old.integrals(mask)
    rows = layout.inventory()
    items = [dict(id=v['key'],indices=list(range(v['qty'])),dims=tuple(v['mm'])) for v in rows]
    groups = []
    for row,options in zip(rows,bounds.options(items,prefix),strict=True):
        groups.append(dict(**row,options=options,maxZ=max(v['z'][1] for v in options)))
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return dict(sources=before,maps=maps,groups=groups,best=allowance(groups))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--folders',type=Path,nargs=3,required=True)
    args = parser.parse_args()
    result = report(args.folders)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
