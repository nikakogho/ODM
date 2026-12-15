"""Compare virtual inventory on four fixed traces with whole-stock pricing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_packspace as pack

ROOT, read = pack.ROOT, pack.read
OUTPUT = 'project/nine-stock-trade.json'
SWEEP = 'project/nine-sweep-map.json'


def sources():
    paths = (pack.OUTPUT, SWEEP, 'project/system-inputs.json', 'scripts/nine_stock_trade.py')
    return pack.sources() | {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def report():
    pins = sources()
    labels = read(pack.OUTPUT)
    if labels != pack.report():
        raise ValueError('Catalogue comparison changed')
    line = read('project/nine-line-cost.json')
    grams = read('project/system-inputs.json')['line']['gramsPerMetre']
    baseline = read(pack.volume.OUTPUT)
    original, = [r for r in baseline['rows'] if r['carriedM'] == 50]
    sweep = read(SWEEP)
    boxes = [sweep[key]['solution']['box']['litres'] for key in ('common', 'withoutContainment')]
    limits = [original['maxReserveL'], 11.64, 15, *boxes]
    # Each shorter case pays for the same whole stock as the 40 m comparison.
    keys = ('stockM', 'lineUsd', 'listedNewUsd', 'listedWithPaidUsd',
            'preferredRoomUsd', 'stretchRoomUsd', 'productPageDrive')
    prices = {}
    for cost in line['costs']:
        price = {k: cost[k] for k in keys}
        if (prices.setdefault(cost['stockM'], price) != price or
                cost['lineKg'] != cost['carriedM']*grams/1000):
            raise ValueError('Inconsistent price or mass for this inventory')

    rows = []
    for carried in (10, 20, 40, 45.72, 50):
        bill = prices[min(stock for stock in prices if stock >= carried)]
        ideal = max(pack.volume.reserve(baseline['diameterMm'], carried, run)['maxL']
                    for run in line['rows'])
        volumes = [ideal*item['factor'] for item in labels['examples']]
        counts = [sum(v <= limit for v in volumes) for limit in limits]
        rows.append(dict(carriedM=carried, lineKg=carried*grams/1000, **bill,
                         idealL=ideal, labelL=volumes, counts=counts))
    if pins != sources():
        raise ValueError('Inputs changed during comparison')
    return dict(sources=pins, paidUsd=line['paidUsd'], limitsL=limits,
                limitOrder=['50 m ideal', '11.64 L', '15 L', 'common', 'withoutContainment'],
                labelOrder=[item['name'] for item in labels['examples']], rows=rows,
                scope='Fixed half-metre trips. Maximum combined reserve across four traces. '
                      'Counts compare three nominal label projections to each volume limit. '
                      'Prices include whole line stock. Storage and other omissions remain open.',
                physicalFit=None, requiredM=None, completeNewUsd=None, completeProjectUsd=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write('\n')
