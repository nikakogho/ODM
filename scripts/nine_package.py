"""Remove both drive and battery prices before testing two-side package allowances."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_cost_room as room

ROOT, cents, require, read = room.ROOT, room.cents, room.require, room.read
OUTPUT = 'project/nine-package.json'
FILES = ('geared-inputs', 'geared-screen', 'system-inputs', 'price-inputs', 'drive-inputs')


def sources():
    paths = [room.OUTPUT, 'scripts/nine_package.py'] + ['project/'+s+'.json' for s in FILES]
    return {**room.sources(), **{p: sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}}


def examples(data, rows):
    historical = {name: read('project/'+name+'.json') for name in FILES}
    system, drive = historical['system-inputs'], historical['drive-inputs']
    unit = historical['price-inputs']['integrated']
    geared = historical['geared-inputs']
    n = system['units']
    require(n == drive['units'] == 2 and unit['batteryIncluded'] is None
            and system['compact']['batteryUsd'] is None, 'Recheck scope')
    # The two original partial baskets remain controls for the subtraction.
    values = {}
    for name, label in [('replacement', 'RS04 with priced pack'), ('reuse', 'Reuse with priced pack')]:
        values[label] = cents(rows[name, 'regular', 0]['driveUsd']) + cents(data['powerUsd'])

    # Retain only the pair price. The old comparison used different line stock,
    # a different harness and different assumptions about included functions.
    fx = geared['fx']
    for item in geared['units']:
        price = cents(n*item['inr']*Decimal(fx['usdPerEur'])/Decimal(fx['inrPerEur']))
        prior, = [s for s in historical['geared-screen']['integrated'] if s['seller'] == item['seller']]
        require(price == cents(prior['pairUsd']), 'Geared pair disagrees with archive')
        values[item['seller']] = price
    for gear in geared['gears']:
        price = n*cents(gear['usd'])
        prior, = [s for s in historical['geared-screen']['separate'] if s['gear'] == gear['id']]
        require(price == cents(prior['pairUsd']), 'Gear pair disagrees with archive')
        values[gear['id']] = price
    values['Unbranded'] = n*cents(unit['unitUsd'])
    values['Unbranded coupon'] = n*cents(unit['discountedUsd'])
    values['ACE-51'] = n*cents(system['compact']['bareUsd'])
    for commercial in drive['commercial']:
        values[commercial['name']] = n*cents(commercial['listingUsd'])
    require(len(values) == 12, 'Changed historical options')
    return values


def report():
    pin = sources()
    data = read(room.OUTPUT)
    require(data == room.report(), 'Changed inventory or prices')
    old = {(r['drive'], r['rope'], r['count']): r for r in data['rows']}
    values = examples(data, old)
    paid, preferred, stretch = [cents(data[k]) for k in ('paidUsd', 'preferredUsd', 'stretchUsd')]
    brakes, limiters = cents(data['brakePairUsd']), cents(data['limiterPairUsd'])
    rows = []
    for rope in ('regular', 'sale'):
        for count in range(4):
            base = old['replacement', rope, count]
            for measurement in (False, True):
                # Zero stock purchases excludes the still unpriced custom harness.
                fixed = brakes + limiters + cents(base['lineUsd'])
                if count:
                    fixed += cents(base['stockUsd'])
                if measurement:
                    fixed += cents(data['measurementUsd'])
                total = paid + fixed
                cap = stretch - total
                for drive in ('replacement', 'reuse'):
                    chosen = old[drive, rope, count]
                    example = chosen['withMeasurement'] if measurement else chosen
                    replacement = cents(chosen['driveUsd']) + cents(data['powerUsd'])
                    require(fixed == cents(example['listedNewUsd'])-replacement and
                            cap == cents(example['stretchRoomUsd'])+replacement,
                            'Unmatched cost after removing prices')
                comparisons = []
                for key, price in values.items():
                    left = cap-price
                    # Extreme accounting counterexample only. No evidence that
                    # either of the omitted functions is present or adequate.
                    merged = left+brakes+limiters
                    comparisons.append(dict(key=key, priceUsd=price/100, leftUsd=left/100,
                                            excluded=left < 0, mergedLeftUsd=merged/100,
                                            mergedExcluded=merged < 0))
                rows.append(dict(rope=rope, count=count, measurement=measurement,
                                 retainedNewUsd=fixed/100, retainedWithPaidUsd=total/100,
                                 preferredRoomUsd=(preferred-total)/100, stretchRoomUsd=cap/100,
                                 comparisons=comparisons))
    require(sources() == pin, 'Inputs changed during comparison')
    return dict(sources=pin, paidUsd=paid/100, preferredUsd=preferred/100, stretchUsd=stretch/100,
                brakePairUsd=brakes/100, limiterPairUsd=limiters/100,
                scope='Room for both drive sides, supply, integrated controls and all omissions. '
                      'Each example is a separate partial cost. Exclusion means that the listed '
                      'items exceed the stretch figure with the retained costs. The merged '
                      'sensitivity also removes both brake and limiter pair prices without evidence '
                      'of replacement. No credit is included in the main comparison.',
                rows=rows, completePackageUsd=None, completeNewUsd=None, completeProjectUsd=None,
                compatible=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
