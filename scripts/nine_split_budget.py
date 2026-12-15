"""Price two storage examples and isolate gross empty mass at fixed inventory."""
import argparse
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

from scripts import nine_stock_budget as costs, nine_stock_scope as scope

ROOT, read, cents = costs.ROOT, costs.read, costs.cents
OUTPUT = 'project/nine-split-budget.json'
INPUTS = ('stock-budget','stock-scope','packspace','stock','stock-motion','range-motion','ledger')


def sources():
    paths = ['project/nine-'+name+'.json' for name in INPUTS]+['scripts/nine_split_budget.py']
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def report():
    pins = sources()
    bill, space, catalogue, stock, ten, thirty_two, ledger = [
        read('project/nine-'+name+'.json') for name in INPUTS]
    if bill != costs.report() or space != scope.report():
        raise ValueError('Earlier comparison changed')
    original, = [r for r in stock['rows'] if r['stockM'] == 50]
    reference = original['gearKg']['nominal']
    rate = stock['kgPerM']
    if not isclose(ledger['shared']['line']['kg'], 50*rate):
        raise ValueError('Changed original line mass')
    for archive in (ten, thirty_two):
        for run in archive['rows']:
            if not isclose(run['gearKg'], reference-(50-2*run['availableEachM'])*rate):
                raise ValueError('Motion comparison changed')
    ceiling = space['limitsL'][2]
    index = {(r['stockM'],r['driveUsd'],r['sizes'],r['storageUsd']):r
             for r in bill['rows'] if r['measurementUsd'] == 0}
    stocks = sorted({k[0] for k in index})

    def price(stock_m, drive, count, unit):
        # Reuse the single-item subtotal and add one more, checking against
        # the storage-free case to prevent charging three times.
        one = index[stock_m,drive,count,unit]
        none = index[stock_m,drive,count,0]
        if cents(one['listedNewUsd'])-cents(none['listedNewUsd']) != cents(unit):
            raise ValueError('Inconsistent single-item charge')
        return {k: (cents(one[k])+sign*cents(unit))/100 for k, sign in (
            ('listedNewUsd',1), ('listedWithPaidUsd',1), ('stretchRoomUsd',-1))}

    rows = []
    for comparison in space['rows']:
        length = comparison['carriedM']
        stock_m = min(s for s in stocks if s >= length)
        base = reference-(50-length)*rate
        for label, litres, example in zip(space['basis'][1:], comparison['sampledL'][1:],
                                          catalogue['examples'], strict=True):
            if label != example['name']:
                raise ValueError('Mismatched catalogue example')
            unit = example['usd']
            kg = None if example['emptyKg'] is None else 2*example['emptyKg']
            rows.append(dict(carriedM=length, stockM=stock_m, name=label, labelL=litres,
                             withinPairUpper=litres<=ceiling, pairUsd=2*cents(unit)/100,
                             pairKg=kg, gearKg=base, additiveKg=None if kg is None else base+kg,
                             **price(stock_m,358.34,0,unit),
                             twoSizes=price(stock_m,358.34,2,unit),
                             productPageDrive=price(stock_m,510,0,unit),
                             twoSizesProductPageDrive=price(stock_m,510,2,unit)))
    if pins != sources():
        raise ValueError('Input changed during comparison')
    return dict(sources=pins, paidUsd=bill['paidUsd'], pairUpperL=ceiling, rows=rows,
                scope='Each row uses two empty price and mass examples from the same label. '
                      'The volume sensitivity applies once to the combined stored inventory. '
                      'Gross mass holds every earlier allowance fixed. Prices omit diagnostics.',
                installedKg=None, completeProjectUsd=None, completeNewUsd=None,
                physicalFit=None, motionVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write('\n')
