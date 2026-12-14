"""Compare a boundary flag and a failed range check on omitted survey rows."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import size_spans as span

ROOT = span.ROOT
OUTPUT = 'project/size-choice.json'
PREVIOUS = span.OUTPUT
FILES = [PREVIOUS,'project/line-inventory.json','project/geared-screen.json','project/price-inputs.json',
         'project/drive-prices.json','project/budget.json','scripts/size_choice.py']


def read(name):
    return json.loads((ROOT/name).read_bytes())


def sources():
    hashes = {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in FILES}
    if read(PREVIOUS)['sources']!=span.sources():
        raise ValueError('Changed survey method')
    for k in FILES[2:5]:
        if read(FILES[1])['sources'][k]!=hashes[k]:
            raise ValueError('Unmatched price evidence')
    return {**span.sources(),**hashes}


def cents(value):
    exact = Decimal(str(value))*100
    if exact!=int(exact):
        raise ValueError('Fractional cent')
    return int(exact)


def prices():
    stock = read(FILES[1])['inventory']
    old,listing,comparison,budget = map(read,FILES[2:6])
    single = cents(listing['harness']['unitUsd'])
    paid,target = cents(budget['paid']),cents(budget['target'])
    if (budget['currency']!='USD' or paid!=cents(old['paidUsd']) or target!=cents(comparison['historicalUsd'])
            or stock['availableM']!=50 or stock['stockM']>=50):
        raise ValueError('Different comparison basis')
    rows = []
    for drive,base in zip(old['integrated'],stock['rows'],strict=True):
        if drive['seller']!=base['seller']:
            raise ValueError('Different drive examples')
        for count,p in enumerate(drive['prices'],1):
            cash = cents(base['twoStockNewUsd'])+(count-1)*single
            if (p['count']!=count or cash!=cents(p['newUsd'])+cents(stock['stockUsd'])
                    or cash+paid!=cents(p['withPaidUsd'])+cents(stock['stockUsd'])):
                raise ValueError('Different stock subtotals')
            rows.append(dict(seller=drive['seller'],count=count,newUsd=cash/100,includingPaidUsd=(cash+paid)/100,
                             roomUsd=(target-paid-cash)/100))
    return dict(paidUsd=paid/100,historicalUsd=target/100,unitUsd=single/100,checked=listing['checked'],
                rows=rows,completeUsd=None,remainingUsd=None)


def evaluate(train,test,count,expected):
    scale,y = span.units(train)
    scores = y[:,1:].sum(1)
    unit = scale//np.ptp(train,axis=0)
    actual = ((test-train.min(0))*unit)[:,1:].sum(1)
    cuts = np.array([scale] if count==2 else span.ordered(train,scores,3)['cuts'])
    bands = np.searchsorted(cuts,scores)
    selected = np.searchsorted(cuts,actual)
    inside = []
    for k in range(count):
        members = train[bands==k]
        inside.append((test>=members.min(0))&(test<=members.max(0)))
    match = np.array(inside)
    valid = match.all(axis=2)
    ids = np.arange(len(test))
    missed = ~valid[selected,ids]
    neither = ~valid.any(axis=0)
    if (int(missed.sum()),int(neither.sum()))!=(expected['outsideSelected'],expected['outsideAll']):
        raise ValueError('Different held-out assignment')
    # If the score is exactly midway between two cuts, check the lower neighbour first.
    nearest = np.abs(actual[:,None]-cuts).argmin(axis=1)
    other = np.where(selected==nearest,nearest+1,nearest)
    if not np.all(abs(other-selected)==1):
        raise ValueError('Non-adjacent choice')
    recover = missed&valid[other,ids]
    delta = int(unit[1:].sum())
    flags = []
    for mm in range(51):
        changed = (np.searchsorted(cuts,actual-mm*delta)!=np.searchsorted(cuts,actual+mm*delta))
        flags.append([int(changed.sum()),int((changed&missed).sum()),int((changed&recover).sum())])
    # The score uses thigh and back only. Count misses a waist check would reveal.
    waist_only = ~match[selected,ids,0]&match[selected,ids,1:].all(axis=1)
    return dict(n=len(test),missed=int(missed.sum()),outsideAll=int(neither.sum()),
                waistOnly=int(waist_only.sum()),nearestRecovered=int(recover.sum()),
                anyAdjacentRecovered=int((missed&((abs(np.arange(count)[:,None]-selected)==1)&valid).any(0)).sum()),
                flags=flags)


def report(rows):
    identity = sources()
    earlier = read(PREVIOUS)
    if span.report(rows)!=earlier:
        raise ValueError('Changed survey or earlier results')
    x = np.array([[r[k] for k in span.AXES] for r in rows],dtype=np.int64)
    fold = np.array([int(sha256(f'ODM:{i}'.encode()).hexdigest(),16)%5 for i in range(len(x))])
    studies = {}
    for size in (2,3):
        results = [evaluate(x[fold!=i],x[fold==i],size,f['sizes'][size-1])
                   for i,f in enumerate(earlier['folds'])]
        sums = {k:sum(r[k] for r in results) for k in results[0] if k!='flags'}
        curve = np.array([r.pop('flags') for r in results]).sum(0)
        studies[str(size)] = dict(**sums,folds=results,
            curve=[dict(mm=i,flagged=int(a),missesFlagged=int(b),recovered=int(c))
                   for i,(a,b,c) in enumerate(curve)])
    if identity!=sources():
        raise ValueError('Changed sources')
    return dict(sources=identity,studies=studies,prices=prices())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(span.survey.survey())
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
