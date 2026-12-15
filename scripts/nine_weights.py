"""Compare published brake masses and seller fields against the revised equipment ledger."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-weights.json'
FILES = ['project/'+name+'.json' for name in (
    'nine-ledger','layout-split','stop-room-inputs','nine-weights-inputs','small-brake-inputs')]


def read(key):
    return json.loads((ROOT/key).read_bytes())


def sources():
    return {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in FILES+['scripts/nine_weights.py']}


def check(condition,message):
    if not condition:
        raise ValueError(message)


def variants(spec,prior):
    maker,listing = spec['maker'],spec['set']
    check(spec['variant']==prior['name'] and maker['operatingNm']==prior['serviceNm']
          and maker['unitG']==1000*prior['catalogueKg'] and listing['headerG']==1000*prior['listingKg']
          and maker['source']==prior['source'] and listing['source']==prior['listing']
          and listing['unitCentsEur']==round(100*prior['unitEur']),'Different brake comparison')
    check(spec['setParts']==['stator','standard aluminium rotor','hub'] and
          maker['boresMm']==[h['boreMm'] for h in spec['hubs']] and
          [s['voltage'] for s in spec['stators']]==[24,103,180,205],'Changed seller coverage')
    check(listing['shippingLabel']=='Versandgewicht' and
          listing['shippingSource']==listing['source']+'?language=de' and
          spec['spareShippingSource'].endswith('?language=de'),'Unconfirmed shipping field')
    parts = [*spec['stators'],spec['rotor'],*spec['hubs']]
    check(len({p['id'] for p in parts})==len(parts) and
          all(p['technicalG']>0 and p['headerG']>0 and p['unitCentsEur']>0 for p in parts),
          'Incomplete spare records')
    rows = []
    for stator,hub in product(spec['stators'],spec['hubs']):
        trio = [stator,spec['rotor'],hub]
        price = sum(t['unitCentsEur'] for t in trio)
        rows.append(dict(voltage=stator['voltage'],boreMm=hub['boreMm'],ids=[t['id'] for t in trio],
                         technicalPairG=2*sum(t['technicalG'] for t in trio),
                         headerPairG=2*sum(t['headerG'] for t in trio),
                         unitCentsEur=price,deltaCentsEur=price-listing['unitCentsEur']))
    return rows,[p['id'] for p in parts if p['technicalG']!=p['headerG']]


def limits(ledger,split):
    base,listed = [x for x in ledger['comparisons'] if x['drive']=='replacement']
    check((base['brakeSource'],listed['brakeSource'])==('catalogue','listing') and
          ledger['referenceKg']==split['wornKg'] and ledger['harnessAllowanceKg']==split['oldHarnessKg']
          and ledger['shared']['power']['kg']==split['powerKg'],'Different allowances')
    ceilings = []
    for frame in ledger['frames']:
        # Keep the reference harness below. Upper and overall limits are distinct.
        upper = base['brakeKg']+frame['unassignedUpperKg']
        bare = upper+ledger['harnessAllowanceKg']
        whole = bare-ledger['referenceKg']
        check(isclose(bare,split['totalKg']-frame['frameKg']-sum(x['kg'] for x in ledger['shared'].values())
                      -base['driveKg'][0]),'Changed carried inventory')
        ceilings.append(dict(kg=frame['kg'],shape=frame['shape'],upperKg=upper,
                             bareKg=bare,referenceKg=whole))
    check(len({(x['kg'],x['shape']) for x in ceilings})==len(ceilings)==9,'Missing cases')
    for k,key in [('beforeHarnessRoomKg','bareKg'),('afterReferenceRoomKg','referenceKg')]:
        check([round(op(x[key] for x in ceilings)-base['brakeKg'],6)
               for op in (min,max)]==base[k],'Reconcile previous headroom')
    return ceilings


def compare(ceilings,pair_g,saving_bound):
    def span(k,credit=0.):
        return [round(op(x[k] for x in ceilings)-pair_g/1000+credit,6) for op in (min,max)]
    return dict(pairKg=pair_g/1000,upperLeftKg=span('upperKg'),beforeHarnessLeftKg=span('bareKg'),
                withReferenceLeftKg=span('referenceKg'),
                upperLeftStrictlyUnderKg=span('upperKg',saving_bound))


def report():
    pin = sources()
    ledger,layout,prior,spec,smaller = map(read,FILES)
    for k,v in ledger['sources'].items():
        check(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Changed ledger input '+k)
    rows,differing = variants(spec,prior['examples'][0])
    shipping = {r['name']:r['unitG'] for r in spec['otherShipping']}
    shipping[spec['variant']] = spec['set']['headerG']
    for records,key in [(prior['examples'],'listingKg'),(smaller['examples'],'sellerKg')]:
        for r in records:
            if r[key] is not None:
                check(shipping[r['name']]==round(1000*r[key]),'Seller shipping records changed')
    split = layout['ledger']
    ceilings = limits(ledger,split)
    # An optimistic bound, never credited as measured weight.
    bound = split['powerKg']-split['packOverKg']+split['pairToleranceKg']
    # German seller pages identify the order header as shipping weight.
    # Preserve the old comparison for audit only. Never pass shipping masses to compare().
    fields = dict(maker=[2*spec['maker']['unitG']],
                  technical=sorted({x['technicalPairG'] for x in rows}))
    scenarios = {k:[compare(ceilings,g,bound) for g in grams] for k,grams in fields.items()}
    archived = {r['brakeSource']:r['brakeKg'] for r in ledger['comparisons'] if r['drive']=='replacement'}
    check(archived==dict(catalogue=scenarios['maker'][0]['pairKg'],
                         listing=2*shipping[spec['variant']]/1000),'Changed baseline')
    check(pin==sources(),'Sources changed')
    return dict(sources=pin,checked=spec['checked'],combinations=rows,differentFields=differing,
                excludedShippingG=shipping,shippingPairKg=archived['listing'],
                limits=ceilings,scenarios=scenarios,savingStrictlyUnderKg=bound,
                installedPairKg=None,matchedConfiguration=None,priceChangeUsd=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write('\n')
