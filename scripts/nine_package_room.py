"""Remove both drive and supply from matched harness and two-storage price cases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_package as package, nine_stock_budget as stock

ROOT, read, cents = package.ROOT, package.read, package.cents
OUTPUT = 'project/nine-package-room.json'
INPUTS = ('stock-budget', 'package', 'split-budget', 'power', 'power-inputs', 'duty',
          'low-speed-inputs', 'reuse-inputs', 'boxes')


def sources():
    paths = ['project/nine-'+name+'.json' for name in INPUTS]+['scripts/nine_package_room.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def evidence(data):
    model = data['power']['model']
    priced = data['power-inputs']
    drive, supply = priced['pricedDrive'], priced['pricedPack']
    bench = data['low-speed-inputs']
    missing = (drive['mappedLosses'], drive['matchedControlResponse'], supply['regenA'],
               supply['packResistanceOhm'], bench['olderOverload']['signedDcW'],
               bench['independentSweep']['signedDcW'])
    if any(x is not None for x in missing):
        raise ValueError('Recheck available signed measurements')
    gear = data['reuse-inputs']['gear']
    boxes = [r['mm'] for r in data['boxes']['layouts']['flat']['items'] if r['key']=='drive']
    thickness = min(*gear['frameMm'],gear['bodyLengthMm']-gear['bodyLengthToleranceMm'])
    if len(boxes)!=2 or not all(min(dims)<thickness for dims in boxes):
        raise ValueError('Recheck separate gear envelope')
    duty, = [r for r in data['duty']['rows'] if r['kg']==120 and r['dt']==.00025]
    back = duty['returnPhase']
    if not (back['peakNm']['watts']<0<back['peakNm']['dcW'] and back['peakNegativeW']['dcW']<0):
        raise ValueError('Reassess signed power observations')
    return dict(shape=data['duty']['shape'], wearerKg=duty['kg'], gearKg=duty['gearKg'],
                stepS=duty['dt'], modeledRatio=model['ratio'], modeledAh=model['capacityAh'],
                pricedRatio=drive['ratio'], pricedAh=supply['capacityAh'],
                oneSide={k:duty['full'][k] for k in ('peakNm','peakPositiveW','peakNegativeW')},
                oneSideReturn={k:back[k] for k in ('peakNm','peakNegativeW','reverseWhileDrawingS')},
                matchedSignedResponse=None, egl34RectangularFit=False)


def report():
    pins = sources()
    data = {k:read('project/nine-'+k+'.json') for k in INPUTS}
    matrix, archive = data['stock-budget'], data['package']
    if matrix != stock.report() or archive != package.report():
        raise ValueError('Price records changed')
    paid, preferred, stretch = [cents(archive[k]) for k in ('paidUsd','preferredUsd','stretchUsd')]
    ledger = read(package.room.OUTPUT)
    ru = [r for r in ledger['rows'] if r['drive']=='replacement' and r['rope']=='regular']
    drive, = {r['driveUsd'] for r in ru}
    power = cents(ledger['powerUsd'])
    options = {r['key']:cents(r['priceUsd']) for r in archive['rows'][0]['comparisons']}
    alt = 2*cents(read(stock.THERMAL)['moduleUnitUsd'])
    options['RS04 product page with priced pack'] = alt+power
    if cents(drive)+power != options['RS04 with priced pack'] or paid != cents(matrix['paidUsd']):
        raise ValueError('Different base prices')
    rows = []
    for case in matrix['rows']:
        if (case['driveUsd']!=drive or not case['sizes'] or not case['storageUsd']
                or case['measurementUsd']):
            continue
        # Single storage already charged in this row. Add its twin once.
        retained = cents(case['listedNewUsd'])+cents(case['storageUsd'])-cents(drive)-power
        total = retained+paid
        cap = stretch-total
        if case['sizes']==2:
            controls = [r for r in data['split-budget']['rows'] if r['stockM']==case['stockM']
                        and cents(r['pairUsd'])==2*cents(case['storageUsd'])]
            if not controls or any(
                    cents(r['twoSizes']['listedWithPaidUsd']) != total+cents(drive)+power
                    or cents(r['twoSizesProductPageDrive']['listedWithPaidUsd']) != total+alt+power
                    for r in controls):
                raise ValueError('Storage or package charged twice')
        comparisons = [dict(key=k,priceUsd=p/100,leftUsd=(cap-p)/100,excluded=p>cap)
                       for k,p in options.items()]
        rows.append(dict(stockM=case['stockM'], sizes=case['sizes'], harnessUsd=case['harnessUsd'],
                         storagePairUsd=2*cents(case['storageUsd'])/100,
                         retainedNewUsd=retained/100, retainedWithPaidUsd=total/100,
                         preferredRoomUsd=(preferred-total)/100, stretchRoomUsd=cap/100,
                         siteKnownWithPaidUsd=total/100, siteCostUsd=None, comparisons=comparisons))
    measured = evidence(data)
    if pins!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=pins, paidUsd=paid/100, rows=rows, evidence=measured,
                scope='Excluded means the illustrated price alone exceeds remaining stretch room. '
                      'Only the three entries explicitly mentioning a priced pack add the pack. '
                      'All prices are partial. Site-held line inventory retains identical purchases.',
                completePackageUsd=None, completeProjectUsd=None, completeNewUsd=None, compatible=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
