"""Compare stored inventory to two equal rear drawing volumes, per side."""
import argparse
from hashlib import sha256
import json
from math import isclose, prod
from pathlib import Path

from scripts import nine_stock_scope as scope

ROOT, read = scope.ROOT, scope.read
OUTPUT = 'project/nine-offset-space.json'
INPUTS = ('lower-offset','stock-scope','stock-motion','lower-shift','offset-shift','packspace-inputs')


def sources():
    files = ['project/nine-'+k+'.json' for k in INPUTS]+['scripts/nine_offset_space.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}


def dimensions(boxes, litres):
    a,b = boxes
    dims = [2*x for x in a['halfMm']]
    if a['halfMm'] != b['halfMm'] or not isclose(prod(dims)/1000, 500*litres):
        raise ValueError('Need two equal rectangular volumes')
    return dims


def report():
    pins = sources()
    drawing, inventory, motion, mass, shift, catalogue = inputs = [
        read('project/nine-'+name+'.json') for name in INPUTS]
    for data in inputs:
        if any(v != pins[k] for k,v in data.get('sources',{}).items() if k in pins):
            raise ValueError('Mixed input snapshots')
    if inventory != scope.report() or shift['boxes'] != drawing['representative']:
        raise ValueError('Changed inventory or offset boxes')
    guarded, = [r for r in drawing['rows'] if r['mask']=='guarded']
    small = dimensions(drawing['representative'], drawing['representativeL'])
    large = dimensions(guarded['boxes'], guarded['litres'])
    representative_ml = drawing['representativeL']*500
    guarded_ml = guarded['litres']*500
    ten, = [r for r in inventory['rows'] if r['carriedM']==10]
    if ten['allTicksUpperL'] is not None:
        raise ValueError('Reassess incomplete trajectories')

    # Check the independent length and mass records before comparing their peaks.
    lengths = []
    for run in motion['rows']:
        dt = run['dt']*1000
        snapshot, = [r for r in shift['rows'] if r['stepMs']==dt and r['sample']=='maximum']
        lighter = run['availableEachM']-run['paidRangeM'][0]
        offset = snapshot['storedKg']/(2*mass['kgPerM'])
        if run['availableEachM']!=5 or not isclose(lighter,offset):
            raise ValueError('Inventory mismatch')
        lengths.append((lighter,offset))
    if len(lengths)!=2:
        raise ValueError('Need both time steps')
    rates = [1000*scope.prior.pack.volume.cylinder(11,1)]
    rates.extend(1000*e['litres']/e['metres'] for e in catalogue['examples'])
    rows = []
    for basis, sampled, covered, rate in zip(inventory['basis'], ten['sampledL'],
                                             ten['boundedL'], rates, strict=True):
        # Input volumes are combined litres. Each side receives half in mL.
        per_side = covered*500
        room = representative_ml-per_side
        rows.append(dict(basis=basis, sampledMl=sampled*500, coveredMl=per_side,
                         lighterMl=max(a for a,b in lengths)*rate,
                         offsetMl=max(b for a,b in lengths)*rate,
                         roomMl=room, roomPct=100*room/representative_ml,
                         guardedRoomMl=guarded_ml-per_side))
    if pins!=sources():
        raise ValueError('Inputs changed during comparison')
    return dict(sources=pins, representativeMl=representative_ml, guardedMl=guarded_ml,
                representativeMm=small, guardedMm=large, rows=rows,
                scope='Per-side arithmetic for 10 m total, equal deployed spans. The offset '
                      'snapshots redistribute the same stored inventory as the lighter run. '
                      'The earlier combined tick bound omits parts of two stopped returns.',
                allTicksUpperMl=None, actualPacking=None, installedKg=None,
                completeProjectUsd=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
