"""Separate the E04 contact model from the older winding comparison."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import fsum
from pathlib import Path

from scripts import carried_mass, climb_scope

ROOT, read = climb_scope.ROOT, climb_scope.read
kg, require = carried_mass.kg, carried_mass.require
INPUT = 'project/traction-inputs.json'
OUTPUT = 'project/traction-ledger.json'
FAMILIES = {
    'common': ('motor', 'battery', 'electrical', 'harness', 'rope'),
    'gear': ('gear',),
    'holding': ('disc', 'caliper', 'release', 'pneumatic_gas'),
    'winding': ('drum', 'traverse_nut', 'carriage', 'traverse_screw', 'traverse_rails',
                'traverse_bearings', 'traverse_transmission'),
    'limits': ('limiter',),
    'interface': ('interfaces', 'interface_support'),
    'frame': ('structure', 'mount_structure'),
    'guidance': ('guide', 'swivel_pivot_shaft', 'swivel_pivot_flange', 'swivel_pivot_housing',
                 'swivel_bearing', 'swivel_yoke', 'swivel_joint'),
}
FILES = (INPUT, 'project/climb-scope.json', 'project/carried-mass.json',
         'project/carried-split.json', 'scripts/traction_ledger.py',
         'scripts/contact_assisted_screen.py', 'docs/contact-first-contract-2026-10-23.md')


def groups(rows, scope):
    require(climb_scope.compare(rows, read('project/mass-bridge.json')) == scope,
            'Archive boundary changed')
    retained = [r for r in rows if r['group'] in {'rope','harness'} or
                any(r['group'] in g for g in climb_scope.GROUPS.values())]
    require(Counter(g for names in FAMILIES.values() for g in names) ==
            Counter(set(r['group'] for r in retained)), 'Duplicate or missing group')
    require(all(r['price'] is None for r in retained), 'Review new prices')
    result = {}
    for label, names in FAMILIES.items():
        part = [r for r in retained if r['group'] in names]
        result[label] = dict(rows=len(part), kg=kg(fsum(r['mass_kg'] for r in part)),
                             groups=list(names))
    require(len(retained) == 103 and
            abs(fsum(v['kg'] for v in result.values()) - scope['retainedKg']) < 1e-8,
            'Retained mass changed')
    return result


def compare(spec, ledger, carried, fractions):
    n = spec['channels']
    require(n == 2 and len(spec['gears']) == 2 and spec['missing'], 'Scope changed')
    require(all(r['priceUsd'] is None for r in [*spec['gears'],spec['brake']]),
            'Review new prices before changing cost comparison')
    trial = carried['historicalComparisonKg']
    common = ledger['common']['kg']
    harness_line = carried['harnessAllowanceKg'] + carried['lineAllowanceKg']
    stress = kg(fsum(ledger[k]['kg'] for k in ('limits','interface','frame')))
    brakes = kg(n * spec['brake']['unitKg'])
    def case(unit):
        gear = kg(n * unit)
        base = kg(common + gear + brakes)
        upper = kg(base - harness_line)
        # The trial mass and distribution are independent comparison axes.
        # Unpriced or unallocated items never complete a case.
        share = []
        for f in fractions:
            space = kg(trial * (1-f) - upper)
            share.append(dict(lowerFraction=f, upperResidualKg=space,
                              withPriorLimitersKg=kg(space - ledger['limits']['kg'])))
        return dict(gearsKg=gear, subtotalKg=base, residualKg=kg(trial-base),
                    stressSubtotalKg=kg(base+stress), stressResidualKg=kg(trial-base-stress),
                    upperSubtotalKg=upper, split=share)
    cases = []
    for item in spec['gears']:
        lo,hi = item['unitKg']
        require(0 < lo <= hi and brakes > 0, 'Invalid mass range')
        cases.append(dict(name=item['name'], endpoints=[case(u) for u in sorted({lo,hi})],
                          installedKg=None, additionalUsd=None, totalUsd=None))
    return dict(trialKg=trial, commonKg=common, brakesKg=brakes, stressKg=stress, cases=cases)


def report():
    spec, scope = read(INPUT), read('project/climb-scope.json')
    rows = read(scope['source'])['components']
    ledger = groups(rows,scope)
    carried = carried_mass.report()
    require(carried == read('project/carried-mass.json'), 'Carried mass changed')
    protocol = read('project/carried-split.json')['protocol']
    fractions = sorted([protocol['archived_lower'], *protocol['alternatives']])
    budget = read('project/budget.json')
    calipers = [r for r in rows if r['group']=='caliper']
    gears = [r for r in rows if r['group']=='gear']
    old = budget['caliperComparison']
    require(len(calipers) == old['qty'] == 4 and len(gears) == 2 and
            all(r['mass_kg']==2.49 for r in calipers) and
            all(r['mass_kg']==4.5 and '25:1' in r['source'] for r in gears),
            'Historical comparison changed')
    require(round(old['qty'] * old['unit'],2)==old['additional'] and
            round(budget['target'] - budget['paid'],2)==budget['headroom'],
            'Cost record mismatch')
    return dict(sources={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in FILES},
                componentDigest=scope['componentDigest'], archived=ledger,
                archivedKg=scope['retainedKg'], archivedCalipersUsd=old['additional'],
                paidUsd=budget['paid'], historicalGapUsd=budget['headroom'],
                missing=spec['missing'], **compare(spec,ledger,carried,fractions))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False), file=stream)
