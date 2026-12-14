"""Reconcile two line inventories without changing the virtual motion or the ledger."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import slower_report as slower

run,READ,require = slower.run,slower.READ,slower.require
OUTPUT = 'project/line-inventory.json'


def sources():
    before = slower.sources()
    require(READ(slower.trial.OUTPUT)['sources']==before,'Different speed comparison')
    files = [slower.trial.OUTPUT,'scripts/line_inventory.py','project/system-inputs.json',
             'project/geared-screen.json','project/basket-limits.json','project/drive-prices.json']
    hashes = {p:sha256((run.ROOT/p).read_bytes()).hexdigest() for p in files}
    require(all(before[p]==hashes[p] for p in files[2:]),'Different inventory inputs')
    return {**before,**hashes}


def inventory(each):
    basket = READ('project/basket-limits.json')
    line = READ('project/system-inputs.json')['line']
    geared = READ('project/geared-screen.json')
    paid = round(100*basket['paidUsd'])
    price = round(100*line['usd'])
    stock = round(line['stockFeet']*.3048,6)
    metres = 2*each
    extra = (metres-basket['metres'])*line['gramsPerMetre']/1000
    require(basket['lineKg']==basket['metres']*line['gramsPerMetre']/1000
            and line['usd']==READ('project/drive-prices.json')['ropeUsd']
            and basket['metres']<=stock<metres and each<=stock,'Revisit stock comparison')
    split = READ('project/light-gear.json')['allocation']
    require(split['lineKg']==basket['lineKg'],'Unmatched old split')
    below = round(split['harnessKg']+split['rollersKg']+basket['lineKg']+extra,6)
    rows = []
    for r in geared['integrated']:
        p, = [q for q in r['prices'] if q['count']==1]
        base = round(r['partialKg']*1e6)
        new = round(p['newUsd']*100)+price
        require(new-price+paid==round(p['withPaidUsd']*100)
                and round((r['dryKg']+basket['lineKg'])*1e6)==base,'Changed inventory')
        mass = base+round(extra*1e6)
        rows.append(dict(seller=r['seller'],ratedNm=r['ratedNm'],partialKg=mass/1e6,
                         room25Kg=(25000000-mass)/1e6,room30Kg=(30000000-mass)/1e6,
                         twoStockNewUsd=new/100,twoStockWithPaidUsd=(paid+new)/100,
                         installedKg=None,completeUsd=None))
    return dict(basketM=basket['metres'],availableM=metres,stockM=stock,allBelowKg=below,
                shortfallM=round(metres-stock,6),extraKg=extra,stockUsd=line['usd'],
                rows=rows)


def measure(folder,pairs,each):
    observations = []
    for p in pairs:
        for r in p['runs']:
            path = folder/f"{p['mode']}-{p['kg']}-{round(1e6*r['dt'])}.json"
            frames = READ(path)['raw']['frames']
            require(run.prior.DIGEST(frames)==r['framesHash'] and len(frames)==r['sampled']['count'],
                    'Changed trajectories')
            lines = [f['lines'][k] for f in frames for k in ('left','right')]
            error = max(abs(v['paid_m']+v['stored_m']-each) for v in lines)
            require(error<1e-8 and min(min(v['paid_m'],v['stored_m']) for v in lines)>=0,'Length mismatch')
            observations.append(dict(mode=p['mode'],kg=p['kg'],dt=r['dt'],count=len(frames),
                                     maxPaidM=max(v['paid_m'] for v in lines),errorM=error))
    require(len(observations)==12,'Incomplete grid')
    return observations


def report(original,folder):
    identity = sources()
    with run.replay.inputs() as folders:
        configs = {m:run.entry.mid.config(folders[m],m) for m in run.PLAN['modes']}
        each, = {c['cable']['available_length_each_m'] for c in configs.values()}
    stock = inventory(each)
    limits = {}
    for m,c in configs.items():
        gear = c['equipment']
        lower = round(gear['mass_kg']*gear['lower_fraction'],6)
        limits[m] = dict(gearKg=gear['mass_kg'],lowerKg=lower,excessKg=round(stock['allBelowKg']-lower,6))
    results = dict(original=measure(original,READ(run.OUTPUT)['pairs'],each),
                   slower=measure(folder,READ(slower.trial.OUTPUT)['pairs'],each))
    require(identity==sources(),'Changed sources')
    return dict(sources=identity,eachM=each,results=results,inventory=stock,limits=limits)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('original','folder','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    result = report(args.original,args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
