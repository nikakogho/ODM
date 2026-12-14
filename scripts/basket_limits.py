"""What can replacements AND unresolved items cost and weigh together?"""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from scripts import drive_prices, system_screen

ROOT = drive_prices.ROOT
OUTPUT = 'project/basket-limits.json'
FILES = ('project/basket-inputs.json',drive_prices.OUTPUT,system_screen.OUTPUT,
         system_screen.DRIVES,'project/packed-layout.json','project/price-inputs.json',
         system_screen.INPUT,'project/drive-inputs.json','scripts/basket_limits.py')
GROUPS = ('brake','gear','limiter')


def mg(kg):
    return round(kg*1_000_000)


def kg(mass):
    return mass/1_000_000


def limits(groups, left, totals, target):
    # Integers in cents and mg. Fixed allowances already in totals stay there.
    rows = []
    for count in range(1,len(groups)+1):
        for change in combinations(groups,count):
            room = left + sum(groups[g]['cents'] for g in change)
            free = [target-total+sum(groups[g]['mg'][i] for g in change)
                    for i,total in enumerate(totals)]
            rows.append(dict(change=list(change),roomUsd=room/100,
                             roomKg=[kg(min(free)),kg(max(free))],
                             positive=room>0 and min(free)>0))
    return rows


def report():
    raw = {name:(ROOT/name).read_bytes() for name in FILES}
    hashes = {name:sha256(data).hexdigest() for name,data in raw.items()}
    inputs,prices,screen,drive,layout,spec,system,parts = [json.loads(raw[k]) for k in FILES[:-1]]
    if prices!=drive_prices.report() or screen!=system_screen.report():
        raise ValueError('Refresh earlier comparisons')
    for prior in [prices,screen,drive]:
        for k,digest in prior['sources'].items():
            if k in hashes and hashes[k]!=digest:
                raise ValueError('Different input '+k)
    info = inputs['expert']
    if (info['name']!=spec['harness']['model'] or info['sheet']!=spec['harness']['chart']
            or info['listing']!=spec['harness']['source'] or inputs['checked']!=prices['checked']):
        raise ValueError('Match the harness price, mass and height chart')
    sizes = {'EXPERT':info['grams'],'AVAO':dict(zip(('0','1','2'),system['harness']['grams'],strict=True))}
    items, = [c['items'] for c in layout['cases'] if c['name']=='refined']
    if sorted(r['key'] for r in items)!=sorted(list(GROUPS)*2+['motor']*2+['controller','other','power']):
        raise ValueError('Changed paired inventory')
    def mass(key,i):
        return sum(mg(r['kg'][i]) for r in items if r['key']==key)
    groups = {k:dict(cents=drive_prices.cents(prices[k+'PairUsd']),
                     mg=[mass(k,i) for i in range(2)]) for k in GROUPS}
    fixed = {k:mass(k,0) for k in ('motor','power','controller','other')}
    for i in range(2):
        if (any(fixed[k]!=mass(k,i) for k in fixed) or
                mass('limiter',i)!=mg(parts['limiter']['kg']*parts['units']) or
                sum(fixed.values())+sum(v['mg'][i] for v in groups.values())!=mg(drive['custom'][i]['poweredPairKg'])):
            raise ValueError('Inconsistent powered pair')
    line = mg(screen['lineKg'])
    support = mg(screen['frameRollersKg'])
    if line!=drive['metres']*system['line']['gramsPerMetre']*1000 or support!=mg(drive['frameRollersKg']):
        raise ValueError('Changed common inventory')
    target = mg(screen['trialKg'])
    battery = inputs['battery']
    if (battery['count']!=28 or battery['packPriceUsd'] is not None
            or not all(v['status']=='Sold out' for v in battery['examples'])):
        raise ValueError('Check the provisional cell screen')
    mass = battery['count']*battery['maxGrams']*1000
    # Cell mass is inside the allowance. Prices are sensitivity cases only.
    cell_prices = sorted(battery['count']*drive_prices.cents(v['unitUsd']) for v in battery['examples'])
    stock = []
    for r in prices['stock']:
        worn, = r['sizes']
        weights = {s:sizes[r['harness']][s] for s in worn}
        known = [g*1000 for g in weights.values() if g is not None]
        if not known or len(worn)!=r['count']:
            raise ValueError('No documented worn mass or unmatched stock')
        # Min and max spanning only sizes with a sourced mass, one worn at a time.
        totals = [mg(d['poweredPairKg'])+line+support+h for d,h in
                  zip(drive['custom'],(min(known),max(known)),strict=True)]
        left = drive_prices.cents(r['leftUsd'])
        if (left+drive_prices.cents(r['withPaidUsd'])!=drive_prices.cents(prices['historicalUsd'])
                or left+sum(g['cents'] for g in groups.values())!=drive_prices.cents(r['roomBeforeDriveUsd'])):
            raise ValueError('Check basket prices')
        cases = limits(groups,left,totals,target)
        def minimum(reserve):
            return min((len(c['change']) for c in cases if c['positive']
                        and drive_prices.cents(c['roomUsd'])>reserve),default=None)
        for c in cases:
            c['afterCellsUsd'] = [(drive_prices.cents(c['roomUsd'])-v)/100 for v in cell_prices]
        stock.append(dict(harness=r['harness'],count=r['count'],wornGrams=weights,
                          partialKg=list(map(kg,totals)),noLineKg=[kg(m-line) for m in totals],
                          noSupportKg=[kg(m-support) for m in totals],listedNewUsd=r['newListedUsd'],
                          withPaidUsd=r['withPaidUsd'],outside=r['outside'],minimum=minimum(0),
                          minimumWithCells=[minimum(v) for v in cell_prices],cases=cases))
    return dict(sources=hashes,checked=inputs['checked'],metres=drive['metres'],lineKg=kg(line),
                cells=dict(examplesUsd=[v/100 for v in cell_prices],maxKg=kg(mass),
                           allowanceLeftAtMaxKg=kg(fixed['power']-mass),packPriceUsd=None),
                supportKg=kg(support),fixedKg={k:kg(v) for k,v in fixed.items()},
                groups={k:dict(kg=list(map(kg,v['mg'])),usd=v['cents']/100) for k,v in groups.items()},
                historicalUsd=prices['historicalUsd'],trialKg=screen['trialKg'],paidUsd=prices['paidUsd'],
                stock=stock,completeKg=None,completeUsd=None,compatible=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
