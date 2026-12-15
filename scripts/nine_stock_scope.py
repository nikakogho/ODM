"""Compare stored inventory on every archived trip to the shared chest region."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_stock_trade as prior

ROOT, read = prior.ROOT, prior.read
OUTPUT = 'project/nine-stock-scope.json'
INPUTS = ('inventory-runs', 'box-witness', 'map-bound', 'map-split', 'stock-trade')


def sources():
    paths = ['project/nine-'+k+'.json' for k in INPUTS]
    paths += ['scripts/nine_stock_scope.py', 'docs/e03-architecture.md']
    return prior.sources() | {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def report():
    pins = sources()
    archive, witness, single, split, stock = inputs = [read('project/nine-'+k+'.json') for k in INPUTS]
    for data in inputs:
        if any(digest != pins[k] for k, digest in data['sources'].items() if k in pins):
            raise ValueError('Mixed study inputs')
    if stock != prior.report() or len(witness['rows']) != 6 or any(
            r['samples'] != 730 or any(r[k] for k in ('body','possible','harness','equipment'))
            for r in witness['rows']):
        raise ValueError('Changed control or box observations')
    one, = {r['maxLitres'] for r in single['rows']
            if r['cohort'] == 'combined' and r['dims'] == [32,24,16]}
    pair, = {r['maxLitres'] for r in split['rows'] if r['shape'] == 'common'}
    limits = [witness['box']['litres'], one, pair]
    runs = archive['rows']
    done = [r for r in runs if r['stop'] is None]
    if (len(runs) != 10 or len(done) != 8 or archive['fullPairSpanUpperM'] is not None
            or any(r['boundedThroughS'] != (12 if r['stop'] else 24) for r in runs)):
        raise ValueError('Recheck time coverage')
    # The two stopped records have a reading at 22 s but no intervening tick bound.
    shortest = 2*min(r['minPaidM'] for r in runs)
    covered = min(shortest, 2*min(r['tickLowerM'] for r in runs))
    complete = 2*min(r['tickLowerM'] for r in done)
    longest = 2*max(max(r['maxPaidM'], r['tickUpperM']) for r in runs)
    if not 0 < covered <= shortest == archive['sampledPairMinM'] or longest > 10:
        raise ValueError('Inconsistent recorded spans')
    rates = [prior.pack.volume.cylinder(read(prior.pack.volume.OUTPUT)['diameterMm'], 1)]
    rates.extend(r['litres']/r['metres'] for r in read(prior.pack.OUTPUT)['examples'])
    rows = []
    for carried in (10,20,32,50):
        sampled, bounded, completed = [
            [(carried-active)*rate for rate in rates] for active in (shortest,covered,complete)]
        rows.append(dict(carriedM=carried, sampledL=sampled, boundedL=bounded, completeL=completed,
                         allTicksUpperL=None,
                         counts=[sum(v<=cap for v in sampled[1:]) for cap in limits],
                         sampledRoomL=[[cap-v for v in sampled] for cap in limits]))
    if sources() != pins:
        raise ValueError('Changed inputs during comparison')
    return dict(sources=pins, limitsL=limits, limitOrder=['sampled box', 'one upper', 'two upper'],
                basis=['ideal']+stock['labelOrder'], rows=rows, sampledActiveMinM=shortest,
                coveredActiveLowerM=covered, completeActiveLowerM=complete,
                scope='Eight full runs and two stopped ascents plus observed readings. '
                      '32 m omits unknown additional storage from the historical screen. '
                      'Two upper bounds apply to axis-aligned boxes in one field only.',
                requiredReserveM=None, requiredM=None, physicalFit=None, installedL=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as target:
        json.dump(result, target, indent=2, allow_nan=False)
        target.write('\n')
