"""Optimistic package thresholds without booking unverified overlap as savings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_package_room as package

ROOT, read, cents = package.ROOT, package.read, package.cents
OUTPUT = 'project/nine-scope-cost.json'
INPUT = 'project/nine-scope-cost-inputs.json'
NAMES = ('Unbranded coupon', 'Unbranded', 'ACE-51', 'ICX', 'ACX')


def sources():
    files = [INPUT, package.OUTPUT, 'project/nine-package.json', 'project/nine-ledger.json',
             'project/system-inputs.json', 'project/joint-inputs.json', 'scripts/nine_scope_cost.py']
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}


def report():
    pins = sources()
    evidence, prior = read(INPUT), read(package.OUTPUT)
    records, ledger = read('project/nine-package.json'), read('project/nine-ledger.json')
    if prior != package.report() or ledger['shared']['controller']['newUsd'] is not None:
        raise ValueError('Recheck the baseline or controller charge')
    paid, preferred, stretch = [cents(records[k]) for k in ('paidUsd','preferredUsd','stretchUsd')]
    service, limiter = cents(records['brakePairUsd']), cents(records['limiterPairUsd'])
    stock = {45.72:cents(read('project/system-inputs.json')['line']['usd']),
             60.96:cents(read('project/joint-inputs.json')['longStock']['regularUsd'])}
    rows = []
    for r in prior['rows']:
        prices = {c['key']:cents(c['priceUsd']) for c in r['comparisons']}
        if (prices['ACX']!=2*cents(evidence['acx']['unitUsd']) or
                prices['ACE-51']!=2*cents(evidence['ace']['unitUsd'])):
            raise ValueError('Commercial price changed')
        # The previous screen had already removed both drives and power.
        new = cents(r['retainedNewUsd'])-service-limiter
        if new != stock[r['stockM']]+cents(r['harnessUsd'])+cents(r['storagePairUsd']):
            raise ValueError('An unrelated purchase changed')
        retained = new+paid
        room = stretch-retained
        options = [dict(key=k, priceUsd=prices[k]/100, leftUsd=(room-prices[k])/100,
                        excluded=prices[k]>room) for k in NAMES]
        # Isolate a brake-only overlap. The power, supply and integration
        # budget remains unknown for these mobility units.
        mobility = preferred-retained-limiter-prices[evidence['mobility']['seller']]
        rows.append(dict(stockM=r['stockM'], sizes=r['sizes'], storagePairUsd=r['storagePairUsd'],
                         retainedNewUsd=new/100, retainedWithPaidUsd=retained/100,
                         preferredRoomUsd=(preferred-retained)/100, stretchRoomUsd=room/100,
                         mobilityBeforeSupplyUsd=(mobility-service)/100,
                         mobilityIfServiceIncludedUsd=mobility/100, comparisons=options))
    coupon, = {cents(r['comparisons'][0]['priceUsd']) for r in rows}
    if pins!=sources():
        raise ValueError('Inputs changed')
    return dict(sources=pins, paidUsd=paid/100, rows=rows, verifiedCreditUsd=0,
                bestCouponBeforeHarnessStorageUsd=(stretch-paid-min(stock.values())-coupon)/100,
                scope='Allow all functions inside a single pair price for a ceiling only. '
                      'Only stock, harness, both enclosures and prior spending remain outside. '
                      'No estimate for missing functionality, site costs or integration.',
                completeProjectUsd=None, completeNewUsd=None, compatible=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
