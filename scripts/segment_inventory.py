"""Trace ownership and conditional upper-segment accounting without assigning shared masses."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import fsum,isclose
from pathlib import Path
from scripts import carried_mass as ledger, segment_scope

ROOT = ledger.ROOT
DRIVE,POWER = ledger.DRIVE,ledger.POWER
SUPPORT = 'Interfaces and support'
SCENARIOS = {'boxes':(DRIVE,POWER),'linked':(DRIVE,POWER,SUPPORT)}


def hashes():
    files = ('scripts/segment_inventory.py','scripts/segment_scope.py','project/segment-scope.json',
             'scripts/carried_mass.py','scripts/climb_scope.py','scripts/mass_bridge.py',
             'project/carried-mass.json','project/climb-scope.json',ledger.mass_bridge.SOURCES['inventory'])
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}


def classify(rows):
    owners = ledger.climb_scope.GROUPS
    by_group = {k:label for label,keys in owners.items() for k in keys}
    bases = {k:label for label,keys in ledger.mass_bridge.BASES.items() for k in keys}
    ledger.climb_scope.compare(rows,ledger.climb_scope.read('project/mass-bridge.json'))
    for i,row in enumerate(rows):
        group = by_group.get(row['group'])
        if row['owner']=='person_harness':
            group,status = 'Harness','shared'
        elif row['owner']=='variable_rope':
            group,status = 'Variable line','distributed'
        elif group is None:
            continue
        elif group in (DRIVE,POWER):
            status = 'boxProxy'
        elif group==SUPPORT:
            status = 'legacyLink'
        else:
            status = 'unassigned'
        yield i,group,status,bases[row['mass_basis']],row['mass_kg']


def subtotal(rows):
    return dict(entries=len(rows),kg=round(fsum(r[-1] for r in rows),9))


def report():
    before = hashes()
    mass = ledger.report()
    scope = segment_scope.report()
    inventory = ledger.mass_bridge.read_sources()['inventory']
    if scope!=ledger.climb_scope.read('project/segment-scope.json'):
        raise ValueError('Changed mass constraint')
    rows = list(classify(inventory['components']))
    total = mass['retainedKg']
    if len({r[0] for r in rows})!=103 or len(rows)!=103 or not isclose(
            subtotal(rows)['kg'],total,abs_tol=1e-8,rel_tol=0):
        raise ValueError('Changed inventory')
    # The old drawing links these four entries by name. This says nothing about
    # which body segment carries them in a wearable.
    links = [change[key] for change in inventory['disconnect_inventory']['changes']
             for key in ('clutch_name','support_name')]
    actual = [inventory['components'][i]['name'] for i,g,*_ in rows if g==SUPPORT]
    if sorted(links)!=sorted(actual) or len(links)!=4:
        raise ValueError('Changed interface linkage')
    groups = defaultdict(list)
    for row in rows:
        groups[row[1]].append(row)
    categories = {}
    for k,items in groups.items():
        categories[k] = dict(**subtotal(items),status=items[0][2],
            indices=[v[0] for v in items],
            evidence={basis:subtotal([v for v in items if v[3]==basis]) for basis in sorted({v[3] for v in items})})
    scenarios = {}
    for key,labels in SCENARIOS.items():
        fixed = [v for v in rows if v[1] in labels]
        upper = round(fsum(categories[g]['kg'] for g in labels),9)
        if not isclose(upper,subtotal(fixed)['kg'],abs_tol=2e-9,rel_tol=0):
            raise ValueError('Group total changed')
        remaining = total-upper
        scenarios[key] = dict(groups=list(labels),upperKg=upper,otherKg=round(remaining,9),
            maximumLowerFraction=remaining/total,upperEntries=len(fixed),
            comparisons=[segment_scope.bound(total,upper,f) for f in (.4,.45,.5)])
    if scenarios['boxes']['upperKg']!=mass['driveAndPowerKg'] or hashes()!=before:
        raise ValueError('Unexpected inputs')
    return dict(sources=before,componentDigest=mass['componentDigest'],equipmentKg=total,
                entries=len(rows),groups=categories,scenarios=scenarios,
                measuredSegmentAssignments=0,actualLowerFraction=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
