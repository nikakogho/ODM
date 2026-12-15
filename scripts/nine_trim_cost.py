"""Reconcile the ten-metre study with two catalogue prices at model capacity."""
import argparse
from hashlib import sha256
import json
from math import isclose, prod
from pathlib import Path

from scripts import nine_split_budget as split

ROOT, read, cents = split.ROOT, split.read, split.cents
OUTPUT = 'project/nine-trim-cost.json'
INPUTS = ('trim-cost-inputs','split-budget','stock-trade','stock','trim-mass','region-motion',
          'power','boxes','pack-inputs','ledger')


def sources():
    paths = ['project/nine-'+k+'.json' for k in INPUTS]
    paths += ['scripts/nine_trim_cost.py','project/budget-preferences.json']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def report():
    pins = sources()
    offers, bill, stock, weight, trim, runs, power, boxes, old, ledger = [
        read('project/nine-'+k+'.json') for k in INPUTS]
    prefs = read('project/budget-preferences.json')
    if bill != split.report() or offers['currency'] != prefs['currency']:
        raise ValueError('Changed price scope')
    chosen, = [r for r in bill['rows'] if r['carriedM']==10 and r['name']=='Petzl BUCKET 15']
    line, = [r for r in stock['rows'] if r['carriedM']==10]
    long, = [r for r in stock['rows'] if r['carriedM']==50]
    base = chosen['twoSizes']
    paid, supply = cents(bill['paidUsd']), cents(old['usd'])
    other = cents(base['listedWithPaidUsd'])-supply
    limit = cents(prefs['stretchTotal'])-other
    if other != cents(base['listedNewUsd'])+paid-supply or chosen['stockM']!=line['stockM']:
        raise ValueError('Unmatched purchase')
    gear = chosen['additiveKg']
    kg_per_lb = old['kgPerLb']
    prior_kg = old['featureLb']*kg_per_lb
    full, = [r['gearKg'] for r in weight['rows'] if r['stockM']==50]
    if not isclose(full['nominal']-prior_kg, full['allowance']-ledger['shared']['power']['kg']):
        raise ValueError('Recheck power mass allocation')
    if len(runs['rows'])!=4 or len(trim['rows'])!=4:
        raise ValueError('Expected both time steps for two models')
    for r in trim['rows']:
        replay, = [s for s in runs['rows'] if s['controlHash']==r['rawHash']]
        if (not isclose(r['gearKg'],gear) or not isclose(r['activeKg']+r['storedKg'],line['lineKg'])
                or not (r['addedKg']==replay['enclosureKg']==chosen['pairKg'])
                or replay['availableEachM']!=5):
            raise ValueError('Different carried mass or inventory')
    box, = [r['mm'] for r in boxes['layouts']['flat']['items'] if r['key']=='power']
    rows = []
    for offer in offers['examples']:
        if any(offer[k]!=power['model'][k] for k in ('series','parallel','capacityAh')):
            raise ValueError('Different topology or capacity')
        price = cents(offer['unitUsd'])
        total = other+price
        rows.append(dict(name=offer['name'], unitUsd=price/100, deltaUsd=(price-supply)/100,
                         listedNewUsd=(total-paid)/100, listedWithPaidUsd=total/100,
                         stretchRoomUsd=(limit-price)/100,
                         pairDrivePageTotalUsd=(cents(chosen['twoSizesProductPageDrive']['listedWithPaidUsd'])
                                               +price-supply)/100,
                         powerBoxRatio=prod(x*25.4 for x in offer['dimensionsIn'])/prod(box),
                         indicativeGearKg=[gear-prior_kg+x*kg_per_lb for x in offer['approxLb']]))
    if pins!=sources():
        raise ValueError('Inputs changed during comparison')
    return dict(sources=pins, rows=rows, paidUsd=paid/100, priorPackUsd=supply/100,
                otherWithPaidUsd=other/100, stretchPackRoomUsd=limit/100,
                lineUsd=line['lineUsd'], longerStockDeltaUsd=(cents(long['lineUsd'])-cents(line['lineUsd']))/100,
                storagePairUsd=chosen['pairUsd'], gearKg=gear, priorPackKg=prior_kg,
                controlCells=trim['controlRegion']['cellsPerSide'], trimCells=trim['region']['cellsPerSide'],
                scope='One whole supply price and mass replaced once. The shape change has static '
                      'checks only. A nominal rectangular volume ratio does not describe installed fit.',
                physicalFit=None, compatible=None, completeProjectUsd=None, completeNewUsd=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(result,target,indent=2,allow_nan=False)
        target.write('\n')
