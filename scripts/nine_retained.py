"""Bound joint costs with service on both sides, drives and power all retained."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_package_room as package

ROOT, read, cents = package.ROOT, package.read, package.cents
OUTPUT = 'project/nine-retained.json'
INPUTS = ('nine-package-room','nine-package','brake-options','brake-options-inputs',
          'nine-weights-inputs','stop-room-inputs')


def sources():
    paths = ['project/'+name+'.json' for name in INPUTS]+['scripts/nine_retained.py']
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def report():
    pins = sources()
    budget, earlier, ratings, listings, parts, reference = [
        read('project/'+name+'.json') for name in INPUTS]
    if budget != package.report() or budget['paidUsd'] != earlier['paidUsd']:
        raise ValueError('Changed retained price basis')
    service = cents(earlier['brakePairUsd'])
    fx = Decimal(ratings['fx']['usdPerEur'])

    def pair(unit_euro_cents):
        return cents(2*unit_euro_cents*fx/100)

    original, = [r for r in reference['examples'] if r['name']==parts['variant']]
    if (original['serviceNm']!=listings['serviceNm'] or ratings['reference']!=parts['variant']
            or service!=pair(parts['set']['unitCentsEur'])):
        raise ValueError('Changed rating or scope')
    alternatives = {parts['variant']:service}
    for item in listings['examples']:
        checked, = [r for r in ratings['examples'] if r['name']==item['name']]
        price = pair(cents(item['unitEur']))
        if price!=cents(checked['pairUsd']) or item['configuredPriceEur'] is not None:
            raise ValueError('Recheck displayed price versus configured scope')
        alternatives[item['name']] = price
    # Alternative item prices from the same seller are counted instead of
    # the set. They are neither confirmed equivalents nor incremental costs.
    partials = {pair(s['unitCentsEur']+parts['rotor']['unitCentsEur']+h['unitCentsEur'])
                for s in parts['stators'] for h in parts['hubs']}
    for i, amount in enumerate(sorted(partials), 1):
        alternatives['Separate price comparison '+str(i)] = amount
    paid, preferred, stretch = [cents(earlier[k]) for k in ('paidUsd','preferredUsd','stretchUsd')]
    rows = []
    for r in budget['rows']:
        prices = {entry['key']:cents(entry['priceUsd']) for entry in r['comparisons']}
        powered = prices['RS04 with priced pack']
        combined = cents(r['retainedWithPaidUsd'])-service
        other = combined+powered
        if other-paid != cents(r['retainedNewUsd'])-service+powered:
            raise ValueError('Prior spending mismatch')
        comparisons = []
        for name, amount in alternatives.items():
            total = other+amount
            comparisons.append(dict(name=name, pairUsd=amount/100, listedNewUsd=(total-paid)/100,
                                    listedWithPaidUsd=total/100, preferredRoomUsd=(preferred-total)/100,
                                    stretchRoomUsd=(stretch-total)/100))
        rows.append(dict(stockM=r['stockM'], sizes=r['sizes'], storagePairUsd=r['storagePairUsd'],
                         otherNewUsd=(other-paid)/100, otherWithPaidUsd=other/100,
                         preferredServiceRoomUsd=(preferred-other)/100,
                         stretchServiceRoomUsd=(stretch-other)/100,
                         preferredCombinedRoomUsd=(preferred-combined)/100,
                         stretchCombinedRoomUsd=(stretch-combined)/100,
                         optimisticBeforeSupplyRoomUsd=(preferred-combined-min(alternatives.values())
                                                        -min(prices.values()))/100,
                         comparisons=comparisons))
    if pins!=sources():
        raise ValueError('Changed comparison inputs')
    return dict(sources=pins, paidUsd=paid/100, servicePairUsd=service/100, rows=rows,
                scope='Shared room includes all omitted costs. Combined room must also pay for '
                      'both drives and power. The cheapest two pair prices omit the supply and '
                      'are an optimistic cost check only. No item is removed from the mission.',
                equivalentPairUsd=None, completeProjectUsd=None, completeNewUsd=None, compatible=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
