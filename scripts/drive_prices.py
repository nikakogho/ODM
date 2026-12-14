"""Bound partial prices for the two-drive comparison. No hardware equivalence assumed."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/drive-prices.json'
FILES = ('project/price-inputs.json', 'project/system-inputs.json', 'project/drive-inputs.json',
         'project/budget.json', 'project/harness-height.json', 'project/system-screen.json',
         'scripts/drive_prices.py')


def cents(value):
    return int((Decimal(str(value)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def report():
    files = {name: (ROOT / name).read_bytes() for name in FILES}
    hashes = {name: sha256(raw).hexdigest() for name, raw in files.items()}
    spec, old, drives, budget, heights, previous = [json.loads(files[k]) for k in FILES[:-1]]
    for name in FILES[1], FILES[3], FILES[4]:
        if previous['sources'][name] != hashes[name]:
            raise ValueError('Review changes to the earlier screen')
    n = old['units']
    if n != drives['units'] or n != 2 or heights['mass_kg'] != [60, 120]:
        raise ValueError('Unexpected comparison scope')
    paid, cap = map(cents, (budget['paid'], budget['target']))
    rope = cents(old['line']['usd'])
    gear = n * cents(spec['gear']['unitUsd'])
    limiter = n * cents(drives['limiter']['usd'])
    # Convert the pair once before rounding to cents.
    brake = cents(n * Decimal(str(spec['brake']['unitEur'])) * Decimal(spec['fx']['usdPerEur']))
    pair = gear + brake + limiter
    stock = []
    for name, harness, key in [('AVAO', old['harness'], 'usd'), ('EXPERT', spec['harness'], 'unitUsd')]:
        chart = heights['charts'][name.lower()]
        if harness['statureMm'] != chart['limits_mm']:
            raise ValueError('Stature intervals changed')
        for count, row in chart['best'].items():
            base = int(count) * cents(harness[key]) + rope
            room = cap - paid - base
            if name == 'AVAO' and room - limiter != cents(previous['stock'][int(count)-1]['leftUsd']):
                raise ValueError('Check limiter and common prices')
            stock.append(dict(harness=name, count=int(count), sizes=row['subsets'],
                              outside=row['excluded_n'], harnessAndLineUsd=base/100,
                              roomBeforeDriveUsd=room/100, afterLimitersUsd=(room-limiter)/100,
                              afterGearsUsd=(room-limiter-gear)/100, newListedUsd=(base+pair)/100,
                              withPaidUsd=(paid+base+pair)/100, leftUsd=(room-pair)/100,
                              roomWithoutLimiterPricesUsd=(room-gear-brake)/100))
    integrated = []
    for key in ('unitUsd', 'discountedUsd'):
        price = cents(spec['integrated'][key])
        integrated.append(dict(coupon=key=='discountedUsd', singleUsd=price/100, pairUsd=price*n/100,
                               pairOverBenchmarkUsd=(price*n-cap)/100))
    return dict(sources=hashes, checked=spec['checked'], historicalUsd=cap/100,
                paidUsd=paid/100, ropeUsd=rope/100, limiterPairUsd=limiter/100,
                gearPairUsd=gear/100, brakePairUsd=brake/100, threePairsUsd=pair/100,
                beforeRopeAndHarnessUsd=(cap-paid-pair)/100, beforeHarnessUsd=(cap-paid-pair-rope)/100,
                sample=heights['sample_n'],
                stock=stock, integrated=integrated, additionalUsd=None, totalUsd=None, equivalent=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
