"""Partial mass and merchandise comparisons, with no inferred hardware equivalence."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from scripts.carried_mass import kg, require
from scripts.climb_scope import ROOT, read

INPUT = 'project/drive-inputs.json'
OUTPUT = 'project/drive-comparison.json'
FILES = (INPUT, 'project/traction-ledger.json', 'project/traction-support.json',
         'project/carried-mass.json', 'project/budget.json', 'project/packed-layout.json', 'scripts/n03_package.py',
         'scripts/drive_comparison.py')


def move_groups(custom, harness_line):
    """At 30 kg only. Optimistically omit external supports, frame and line handling."""
    rows, = [c['items'] for c in read('project/packed-layout.json')['cases'] if c['name']=='refined']
    chain = ('motor','gear','limiter','brake')
    groups = chain + ('power','controller','other')
    require(sorted(r['key'] for r in rows)==sorted(groups+chain), 'Check paired groups')
    weights = [[kg(sum(r['kg'][i] for r in rows if r['key']==g)) for g in groups] for i in (0,1)]
    require([kg(sum(w)) for w in weights]==[c['poweredPairKg'] for c in custom],
            'Box masses and ledger diverge')
    feasible = []
    for bits in product((False, True), repeat=len(groups)):
        lower = [kg(sum(m for flag,m in zip(bits,w) if flag)) for w in weights]
        upper = [kg(sum(w)-mass) for w,mass in zip(weights,lower)]
        if max(lower)+harness_line <= 12 and max(upper) <= 18:
            feasible.append(dict(moved=[g for g,flag in zip(groups,bits) if flag],
                                 lowerBoxesKg=lower, upperBoxesKg=upper,
                                 together=len(set(bits[:len(chain)]))==1))
    return dict(tested=2**len(groups), lowerRoomKg=kg(12-harness_line),
                mechanicalKg=[kg(sum(w[:len(chain)])) for w in weights],
                intact=sum(r['together'] for r in feasible), passing=feasible)


def report():
    spec = read(INPUT)
    ledger = read('project/traction-ledger.json')
    support = read('project/traction-support.json')
    inventory = read('project/carried-mass.json')
    budget = read('project/budget.json')
    n = spec['units']
    metres = spec['metresPerSide'] * n
    line = kg(metres * spec['historicalGramsPerM'] / 1000)
    proxy = kg(metres * spec['illustrativeGramsPerM'] / 1000)
    harness = inventory['harnessAllowanceKg']
    limits = kg(spec['limiter']['kg'] * n)
    require(n == 2 and metres == 40 and line == inventory['lineAllowanceKg']
            and limits == ledger['archived']['limits']['kg'], 'Check historical scope')
    require(ledger['trialKg'] == support['trialKg'] == 40 and
            ledger['paidUsd'] == budget['paid'], 'Review control and ledger')
    family, = [r for r in ledger['cases'] if r['name']=='PLE080']
    extra = kg(ledger['archived']['frame']['kg'] + support['rollersKg'])
    scope = [20, 30, ledger['trialKg']]

    def case(name, powered, rope, spend):
        require(powered > 0 and rope > 0 and spend > 0, 'Missing catalogue input')
        dry = kg(powered + harness)
        full = kg(dry + rope)
        return dict(name=name, poweredPairKg=powered, lineKg=rope, noLineKg=dry,
                    fullKg=full, remainingKg=[kg(t-full) for t in scope],
                    listedPairUsd=round(spend, 2),
                    paidPlusListedUsd=round(spend+budget['paid'], 2),
                    completeUsd=None, installedKg=None, equivalent=None)

    groups, custom = [], []
    for endpoint in family['endpoints']:
        group = kg(endpoint['gearsKg'] + ledger['brakesKg'] + limits)
        groups.append(group)
        power = kg(ledger['commonKg'] - harness - line + group)
        row = case('Separate', power, line, spec['limiter']['usd'] * n)
        require(kg(endpoint['subtotalKg'] + limits) == row['fullKg'], 'Repeated allowance')
        split, = [r for r in endpoint['split'] if r['lowerFraction'] == .4]
        require(kg(scope[-1]*.6-power) == split['withPriorLimitersKg'],
                'Check the 60/40 upper layout')
        row['upperGapKg'] = [kg(t*.6-power) for t in scope]
        row['requiredUpperPercent'] = [round(100*power/t,2) for t in scope]
        check, = [r for r in support['cases'] if r['family'] == family['name']
                  and r['gearsKg'] == endpoint['gearsKg']]
        row['withFrameRollersKg'] = kg(row['fullKg'] + extra)
        require(kg(scope[-1] - row['withFrameRollersKg']) == check['remainingBeforeInterfaceKg'],
                'Support comparison diverged')
        custom.append(row)
    integrated = [case(c['name'], kg(n*c['unitWithBatteryKg']), proxy, n*c['listingUsd'])
                  for c in spec['commercial']]
    require([c['name'] for c in integrated] == ['ICX','ACX'], 'Review benchmark scope')
    return dict(sources={p:sha256((ROOT/p).read_bytes()).hexdigest() for p in FILES},
                checked=spec['checked'], metres=metres, harnessKg=harness,
                trialsKg=scope, paidUsd=budget['paid'], historicalUsd=budget['target'],
                groupKg=groups, frameRollersKg=extra,
                groupSpaceKg=[kg(t-ledger['commonKg']-extra) for t in scope],
                custom=custom, integrated=integrated, moves=move_groups(custom, kg(harness+line)),
                burden=[dict(wearerKg=w, combinedKg=[w+t for t in scope],
                             gearPercent=[round(100*t/w,1) for t in scope])
                        for w in range(60,121,10)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False), file=stream)
