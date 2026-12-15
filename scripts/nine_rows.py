"""Static screen of equal-envelope rear box row permutations. Virtual aggregates only."""
import argparse
from dataclasses import replace
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path

from scripts import nine_depth_inputs as inputs, nine_depth_stance as stance

require, read, ROOT = inputs.require, inputs.read, inputs.ROOT
OUTPUT = 'project/nine-rows.json'
GROUPS = dict(L=(0,1,2,3), D=(4,5,6), B=(7,8))
BASE = 'LDB'
ORDERS = [''.join(k) for k in permutations(BASE)]
OFFSETS = (0,5,10)


def sources():
    pin = stance.sources()
    require(read(stance.OUTPUT)['sources'] == pin, 'Changed standing comparison')
    return {**pin, **{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
                      (stance.OUTPUT, 'scripts/nine_rows.py')}}


def geometry(order, closer=0):
    require(order in ORDERS and closer >= 0, 'Invalid row choice')
    layout = read('project/nine-boxes.json')['layouts']['flat']['items']
    require([v['index'] for v in layout] == list(range(9)), 'Unexpected index')
    bottom = 10.
    for k in order:
        group = [layout[i] for i in GROUPS[k]]
        lo = min(x['centre'][1]-x['mm'][1]/2 for x in group)
        hi = max(x['centre'][1]+x['mm'][1]/2 for x in group)
        for x in group:
            x['centre'][1] += bottom-lo
            if k != 'L':
                x['centre'][2] += closer
        bottom += hi-lo+3
    require(abs(bottom-3-428.4)<1e-8, 'Changed height')
    for i, a in enumerate(layout):
        for b in layout[:i]:
            gap = max(abs(x-y)-(w+h)/2 for x,y,w,h in zip(a['centre'],b['centre'],a['mm'],b['mm']))
            require(gap >= 3-1e-8, 'Lost separation')
    return layout


def shift(items, pack):
    parts, _ = stance.depth.inventory()
    if pack == 'allowance':
        parts[4] = (stance.depth.pack.ALLOWANCE, *parts[4][1:])
    else:
        require(pack == 'nominal', 'Unknown pack')
    return tuple(sum(w*(item['centre'][axis+1]-old[axis]) for (w,*old), item
                     in zip(parts, items, strict=True))/1000 for axis in (0,1))


def moved(frames, delta):
    dy,dz = delta
    return [replace(f,y=f.y+dy,z=f.z+dz) for f in frames]


def margins(rows, frames, mass, offset):
    return [[f.margin(r['kg'] if mass=='paired' else int(mass), r['profile']['stature'],
                      r['planeMm']-10+offset) for f in frames] for r in rows]


def stats(values):
    return dict(minMm=min(map(min,values)), failAny=sum(min(v)<=0 for v in values),
                failAll=sum(max(v)<=0 for v in values))


def paired():
    rows = inputs.paired()
    old = read(inputs.OUTPUT)
    require(all(old[k]==v for k,v in inputs.aggregate(rows).items()), 'Changed sample')
    return rows


def report():
    pin = sources()
    rows = paired()
    frames, error = stance.templates()
    old = read(stance.OUTPUT)
    result = {}
    for order in ORDERS:
        layout = geometry(order)
        by_pack = result[order] = dict(centresMm=[v['centre'] for v in layout])
        for k in stance.PACKS:
            delta = shift(layout, k)
            require(abs(delta[1]) < 1e-12, 'Changed depth')
            models = moved(frames[k],delta)
            entry = by_pack[k] = dict(verticalMomentChangeKgM=delta[0])
            for mass in stance.MASSES:
                entry[mass] = {}
                for off in OFFSETS:
                    r = stats(margins(rows, models, mass, off))
                    if order == BASE:
                        ref = old['cases'][k][mass]['offsets'][str(off)]
                        require(all(abs(ref[a]-v) < 1e-9 for a,v in r.items()), 'Lost original row control')
                    entry[mass][str(off)] = r
    require(sources() == pin, 'Changed sources')
    return dict(sources=pin, seed=inputs.pilot.SEED, drawings=len(rows), gearKg=old['gearKg'],
                groups=GROUPS, offsetsMm=OFFSETS, maxErrorMm=error, orders=result,
                scope='Zero line pull. Row keys run from bottom to top. Keep the nine boxes, '
                      'relative positions within rows, masses, 3 mm row gaps and common rear plane. '
                      'Use the same paired sample and independent endpoint masses as nine-depth-stance.',
                geometryClearance=None, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    data = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
