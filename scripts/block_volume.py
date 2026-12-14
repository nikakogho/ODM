"""Compare the two fixed viewer blocks with the retained drive and power proxies."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from math import fsum, hypot, isclose, prod
from pathlib import Path
import subprocess

from scripts import carried_mass as mass, mass_bridge, climb_scope

ROOT = mass.ROOT
GROUPS = climb_scope.GROUPS[mass.DRIVE] | climb_scope.GROUPS[mass.POWER]
EPS = 1e-7


def hashes():
    paths = ['scripts/block_volume.py','scripts/block_volume.js','desk/carried.js','desk/fixed.js',
             'desk/rig-model.js','project/rig-profiles.json','project/carried-mass.json',
             'scripts/carried_mass.py','scripts/climb_scope.py','scripts/mass_bridge.py',
             mass_bridge.SOURCES['inventory'],mass_bridge.SOURCES['relocated']]
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def viewer():
    data = json.loads(subprocess.check_output(['node',str(Path(__file__).with_suffix('.js'))]))
    if len(data)!=13 or any(len(row)!=2 for row in data):
        raise ValueError('Changed viewer')
    box = [round(v,8) for v in data[0][0]]
    if len(box)!=3 or not all(v>0 for v in box) or any(
            abs(v-u)>EPS for row in data for b in row for v,u in zip(box,b,strict=True)):
        raise ValueError('Variable block size')
    return box


def entries():
    docs = mass_bridge.read_sources()
    selected = [v for v in docs['inventory']['components'] if v['group'] in GROUPS]
    alt = {v['name']:v for v in docs['relocated']['components'] if v['group'] in GROUPS}
    if len(selected)!=17 or {v['name'] for v in selected}!=set(alt):
        raise ValueError('Changed scope')
    for row in selected:
        dim = row['dimensions_m']
        if row['shape']!='uniform_box_proxy' or len(dim)!=3 or not all(0<x<2 for x in dim):
            raise ValueError('Unexpected proxy')
        if dim!=alt[row['name']]['dimensions_m']:
            raise ValueError('Changed dimensions')
    return selected


def sizes(rows):
    return [tuple(round(1000*x,8) for x in v['dimensions_m']) for v in rows]


def litres(dims):
    return prod(dims)/1e6


def obstruction(item,block):
    # A k-dimensional central section through the k largest item axes has a
    # line in common with a parallel translate of the smallest (4-k) box axes.
    # Its central chord cannot be shorter than the smallest of those k edges.
    a,b = sorted(item),sorted(block)
    if any(not 0<v<1e6 for v in [*a,*b]) or len(a)!=3 or len(b)!=3:
        raise ValueError('Need positive box lengths')
    if a[0]>b[0]+EPS:
        return 'width'
    if a[1]>hypot(*b[:2])+EPS:
        return 'section'
    if hypot(*a)>hypot(*b)+EPS:
        return 'diagonal'
    if all(x<=y+EPS for x,y in zip(a,b,strict=True)):
        return 'axisFit'
    return 'unknown'


def overlap(rows):
    # The selected archive poses have axis-aligned cuboids, including 180 degree flips.
    intervals = []
    for r in rows:
        if any(abs(abs(v)-int(i==j))>1e-9 for i,row in enumerate(r['rotation']) for j,v in enumerate(row)):
            raise ValueError('Handle rotated boxes before comparing')
        intervals.append([(c-d/2,c+d/2) for c,d in zip(r['center_m'],r['dimensions_m'],strict=True)])
    def common(group):
        return 1000*prod(max(0,min(x[1] for x in dim)-max(x[0] for x in dim)) for dim in zip(*group,strict=True))
    if any(common(group)>1e-10 for group in combinations(intervals,3)):
        raise ValueError('Triple overlap needs union correction')
    both = [v for group in combinations(intervals,2) if (v:=common(group))>1e-10]
    return dict(pairs=len(both),litres=round(fsum(both),8))


def report():
    before = hashes()
    ledger = mass.report()
    if ledger!=json.loads((ROOT/'project/carried-mass.json').read_bytes()):
        raise ValueError('Reconcile mass again')
    rows,block = entries(),viewer()
    if mass.lines(rows)!=ledger['driveAndPowerEntries']:
        raise ValueError('Unmatched entry')
    breakdown = []
    for line in ledger['driveAndPowerEntries']:
        matches = [v for v in rows if v['mass_basis']==line['basis'] and isclose(
            v['mass_kg'],line['unitKg'],abs_tol=1e-9)]
        if len(matches)!=line['qty'] or len(set(sizes(matches)))!=1:
            raise ValueError('Ambiguous line')
        dim = sizes(matches)[0]
        breakdown.append(dict(label=line['label'],qty=len(matches),kg=line['kg'],mm=dim,
            litres=round(litres(dim)*len(matches),8),check=obstruction(dim,block)))
    total = fsum(litres(b) for b in sizes(rows))
    if abs(total-fsum(v['litres'] for v in breakdown))>EPS:
        raise ValueError('Volume mismatch')
    capacity = 2*litres(block)
    correction = overlap(rows)
    counts = Counter(obstruction(dim,block) for dim in sizes(rows))
    if before!=hashes():
        raise ValueError('Sources changed')
    return dict(sources=before,viewerMm=block,pairLitres=round(capacity,8),
        ledgerKg=ledger['driveAndPowerKg'],entries=breakdown,counts=dict(counts),sumLitres=round(total,8),
        overlap=correction,unionLitres=round(total-correction['litres'],8),ratio=round(total/capacity,8),
        measuredLitres=None,installedLitres=None)

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
