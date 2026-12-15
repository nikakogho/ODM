"""Separate continuously stored inventory from the change over four short traces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_stock_trade as stock

ROOT, read = stock.ROOT, stock.read
BOUND = 'project/nine-map-bound.json'
OUTPUT = 'project/nine-inventory-span.json'


def sources():
    files = (BOUND, stock.OUTPUT, 'scripts/nine_inventory_span.py')
    return stock.sources() | {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in files}


def report():
    pins = sources()
    prior = read(stock.OUTPUT)
    if prior != stock.report():
        raise ValueError('Inventory comparison changed')
    bound = read(BOUND)
    refined = [r for r in bound['rows'] if r['cohort'] == 'combined' and r['dims'] == [32,24,16]]
    if ({r['mask'] for r in refined} != {'guarded','surface','openTube','open28','open56'}
            or bound['sources'][stock.SWEEP] != pins[stock.SWEEP]):
        raise ValueError('Need combined refined bounds on the same grid')
    upper, = {r['maxLitres'] for r in refined}
    limits = [prior['limitsL'][3], upper, prior['limitsL'][0]]
    runs = read('project/nine-line-cost.json')['rows']
    baseline, = [r for r in prior['rows'] if r['carriedM'] == 50]
    if any(2*r['availableEachM'] != baseline['carriedM'] for r in runs):
        raise ValueError('Different total inventory')
    low = 2*min(r['minPaidM'] for r in runs)
    high = 2*max(r['maxPaidM'] for r in runs)
    swing = high-low
    constant = baseline['carriedM']-high
    labels = read(stock.pack.OUTPUT)['examples']
    rates = [stock.pack.volume.cylinder(read(stock.pack.volume.OUTPUT)['diameterMm'], 1)]
    rates.extend(item['litres']/item['metres'] for item in labels)
    rows = []
    peaks = [baseline['idealL']]+baseline['labelL']
    for name, rate, maximum in zip(['Ideal']+prior['labelOrder'], rates, peaks, strict=True):
        change = swing*rate
        rows.append(dict(name=name, litresPerM=rate, swingL=change,
                         roomL=[v-change for v in limits], baselineMinL=constant*rate,
                         baselineMaxL=maximum, baselineRoomL=[v-maximum for v in limits]))
    if pins != sources():
        raise ValueError('Inputs changed during comparison')
    return dict(sources=pins, activeMinM=low, activeMaxM=high, swingM=swing,
                baselineAlwaysStoredM=constant, baselineMaxStoredM=constant+swing,
                limitsL=limits, limitOrder=['sampled box', 'refined upper bound', 'ideal reference'],
                rows=rows, paidUsd=prior['paidUsd'], baseline=baseline,
                scope='Four short traces only. Both active spans remain carried. Room after the '
                      'cross-run swing must cover unknown additional reserve and overhead. '
                      'Stock bill and onboard power held fixed. No motion replay.',
                unavoidableReserveM=None, requiredM=None, physicalFit=None,
                completeNewUsd=None, completeProjectUsd=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write('\n')
