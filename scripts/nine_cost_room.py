"""Reconcile dated price examples and test the room left for unpriced work."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-cost-room.json'
FILES = ('budget', 'budget-preferences', 'cost-options', 'drive-inputs', 'joint-inputs',
         'price-inputs', 'stop-room-inputs', 'technic-inputs', 'harness-height',
         'technic-budget', 'stop-room', 'harness-room', 'nine-ledger')


def read(path):
    return json.loads((ROOT / path).read_bytes())


def sources():
    paths = ['project/'+name+'.json' for name in FILES] + ['scripts/nine_cost_room.py']
    return {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cents(amount):
    return int((Decimal(str(amount))*100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def measurement(studies):
    """The same optional study items occur in four mutually exclusive baskets."""
    options = studies['options']
    shared = {'Phidgets FRC4165_0', 'Phidgets 1046_1'}
    require(len(options) == 4, 'Changed study options')
    pairs = []
    for option in options:
        entries = option['items']
        require(option['currency'] == 'USD' and option['scope'] == 'One unoccupied drive study'
                and sum(v['qty']*cents(v['unit']) for v in entries) == cents(option['subtotal']),
                'Study scope or subtotal changed')
        pair = {v['name']: cents(v['unit']) for v in entries if v['name'] in shared}
        require(set(pair) == shared and sum(v['qty'] for v in entries if v['name'] in shared) == 2
                and all(v['qty'] == 1 for v in entries if v['name'] in shared),
                'Missing or repeated study item')
        pairs.append(pair)
    require(all(p == pairs[0] for p in pairs), 'No common measurement comparison')
    return sum(pairs[0].values())


def report():
    pin = sources()
    data = {name: read('project/'+name+'.json') for name in FILES}
    for name in ('technic-budget', 'stop-room', 'harness-room', 'nine-ledger'):
        for path, digest in data[name]['sources'].items():
            if path in pin:
                require(pin[path] == digest, 'Stale comparison '+path)
    budget, prefs = data['budget'], data['budget-preferences']
    paid = sum(cents(item['paid']) for item in budget['inventory'])
    preferred, stretch = cents(prefs['preferredTotal']), cents(prefs['stretchTotal'])
    require(prefs['includesPastSpending'] and prefs['currency'] == budget['currency'] == 'USD'
            and paid == cents(budget['paid']) == cents(data['nine-ledger']['paidUsd']),
            'Prior spending changed')

    joint = data['joint-inputs']
    fx = joint['fx']
    usd = Decimal(fx['usdPerEur'])
    replacement = cents(2*joint['actuator']['unitCny']*usd/Decimal(fx['cnyPerEur']))
    reuse = 2*cents(data['price-inputs']['gear']['unitUsd'])
    spec, = [r for r in data['stop-room-inputs']['examples'] if r['name'] == 'BFK458-12N']
    brake = cents(2*Decimal(str(spec['unitEur']))*usd)
    power = cents(joint['pack']['usd'])
    limiters = 2*cents(data['drive-inputs']['limiter']['usd'])
    stock = joint['longStock']
    require(stock['feet'] == 200 and data['harness-room']['carriedM'] == 50,
            'Recheck purchased and carried quantities')
    extra = measurement(data['cost-options'])
    height = data['harness-height']
    chart = height['charts']['expert']
    sizes = data['technic-inputs']['sizes']
    require(chart['limits_mm'] == {s: [x*10 for x in v['statureCm']] for s, v in sizes.items()},
            'Recompute stature subsets')
    archived, = [r for r in data['stop-room']['examples'] if r['name'] == spec['name']]
    bare, = [r for r in data['harness-room']['examples'] if r['name'] == spec['name']]

    def margins(new):
        total = paid+new
        room = stretch-total
        # Each replacement is a separate sensitivity. Restore just the item
        # that is being repriced, never both allowances in the same figure.
        return dict(listedNewUsd=new/100, listedWithPaidUsd=total/100,
                    preferredRoomUsd=(preferred-total)/100, stretchRoomUsd=room/100,
                    powerAndOmissionsUsd=(room+power)/100, brakeAndOmissionsUsd=(room+brake)/100,
                    preferredBrakeAndOmissionsUsd=(preferred-total+brake)/100)

    rows = []
    for drive, purchase in [('replacement', replacement), ('reuse', reuse)]:
        for rope in ('regular', 'sale'):
            line = cents(stock[rope+'Usd'])
            base = purchase+brake+power+limiters+line
            require(base == cents(bare['costs'][rope]['newUsd'])+purchase-replacement,
                    'Different harness-free subtotal')
            if rope == 'regular':
                controls = [r for r in data['nine-ledger']['comparisons'] if r['drive'] == drive]
                require(controls and all(cents(r['listedNewUsd']) == base and
                        cents(r['withPaidUsd']) == base+paid for r in controls), 'Ledger mismatch')
            for count in range(4):
                new, price, selected, outside = base, None, None, None
                if count:
                    best = chart['best'][str(count)]
                    selected, = best['subsets']
                    outside = best['excluded_n']
                    price = sum(cents(sizes[s]['usd']) for s in selected)
                    prior, = [r for r in data['technic-budget']['rows']
                              if r['rope'] == rope and r['count'] == count]
                    require(len(selected) == count and prior['sizes'] == selected
                            and prior['outside'] == outside and cents(prior['stockUsd']) == price,
                            'Stock or height subset mismatch')
                    new += price
                    old, = [r for r in archived['costs'] if r['rope'] == rope and r['count'] == count]
                    require(new+paid == cents(old['totalUsd'])+purchase-replacement,
                            'Changed service cost basis')
                rows.append(dict(drive=drive, rope=rope, lineUsd=line/100, driveUsd=purchase/100,
                                 count=count, sizes=selected, outside=outside,
                                 stockUsd=None if price is None else price/100,
                                 **margins(new), withMeasurement=margins(new+extra)))
    require(sources() == pin, 'Changed inputs during comparison')
    return dict(sources=pin, currency='USD', paidUsd=paid/100, preferredUsd=preferred/100,
                stretchUsd=stretch/100, measurementUsd=extra/100, heightSample=height['sample_n'],
                brakePairUsd=brake/100, limiterPairUsd=limiters/100, powerUsd=power/100,
                rows=rows, customHarnessUsd=None, completeProjectUsd=None,
                completeNewUsd=None, installedKg=None, fitVerified=None, matchingHardware=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
