"""Compare omitted costs under two whole-stock bills and two drive prices."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from scripts import nine_cost_room as room, nine_stock_trade as trade

ROOT, read, cents = room.ROOT, room.read, room.cents
OUTPUT = 'project/nine-stock-budget.json'
THERMAL = 'project/nine-thermal-inputs.json'


def sources():
    files = (trade.OUTPUT, room.OUTPUT, THERMAL, 'scripts/nine_stock_budget.py')
    pins = {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in files}
    return pins | trade.sources() | room.sources()


def report():
    pins = sources()
    ledger, stock = read(room.OUTPUT), read(trade.OUTPUT)
    if ledger != room.report() or stock != trade.report() or ledger['paidUsd'] != stock['paidUsd']:
        raise ValueError('Earlier ledgers changed')
    paid = cents(ledger['paidUsd'])
    preferred, stretch = cents(ledger['preferredUsd']), cents(ledger['stretchUsd'])
    refs = {r['count']: r for r in ledger['rows']
            if r['drive'] == 'replacement' and r['rope'] == 'regular'}
    drive = cents(refs[0]['driveUsd'])
    alternative = 2*cents(read(THERMAL)['moduleUnitUsd'])
    storage = [0]+[cents(r['usd']) for r in read(trade.pack.OUTPUT)['examples']]
    avao = cents(read('project/system-inputs.json')['harness']['usd'])
    outside = read('project/harness-height.json')['charts']['avao']['best']['1']['excluded_n']
    common = sum(cents(ledger[k]) for k in ('brakePairUsd','limiterPairUsd','powerUsd'))

    def totals(new):
        total = new+paid
        return dict(listedNewUsd=new/100, listedWithPaidUsd=total/100,
                    preferredRoomUsd=(preferred-total)/100, stretchRoomUsd=(stretch-total)/100)

    rows, single = [], []
    # The 40 m row represents all cases billed at the same 45.72 m stock price.
    for case in stock['rows']:
        if case['carriedM'] not in (40, 50):
            continue
        for pair, original in ((drive, case), (alternative, case['productPageDrive'])):
            base = common+pair+cents(case['lineUsd'])
            if any(original[k] != value for k, value in totals(base).items()):
                raise ValueError('Whole-stock bill mismatch')
            prices = dict(stockM=case['stockM'], driveUsd=pair/100)
            single.append(dict(**prices, harnessUsd=avao/100, outside=outside, **totals(base+avao)))
            for count, sensor, bag in product(refs, [0, cents(ledger['measurementUsd'])], storage):
                harness = cents(refs[count]['stockUsd']) if count else 0
                rows.append(dict(**prices, sizes=count, outside=refs[count]['outside'],
                                 harnessUsd=refs[count]['stockUsd'], measurementUsd=sensor/100,
                                 storageUsd=bag/100, **totals(base+harness+sensor+bag)))
    if pins != sources():
        raise ValueError('Inputs changed during comparison')
    return dict(sources=pins, paidUsd=paid/100, rows=rows, singleAvao=single,
                scope='Separate TECHNIC stock, single storage and diagnostic price examples. '
                      'Zero indicates omission from the subtotal. AVAO alone replaces all three. '
                      'Remaining prices, installed mass and fit are unresolved.',
                completeProjectUsd=None, completeNewUsd=None, customHarnessUsd=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write('\n')
