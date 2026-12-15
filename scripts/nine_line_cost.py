"""Compare inventory prices and reconstruct the virtual half-metre replay lengths."""
import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from scripts import nine_duty as duty, nine_cost_room as room

ROOT, read, require = duty.ROOT, duty.read, duty.require
OUTPUT = 'project/nine-line-cost.json'
cases, cents = duty.runs.cases, room.cents


def sources():
    pin = duty.sources()
    require(read(duty.OUTPUT)['sources']==pin, 'Changed duty comparison')
    for key, value in room.sources().items():
        require(pin.setdefault(key,value)==value, 'Different ledger inputs')
    for key in (duty.OUTPUT, room.OUTPUT, 'project/system-inputs.json', 'project/nine-thermal.json',
                'scripts/nine_line_cost.py'):
        value = sha256((ROOT/key).read_bytes()).hexdigest()
        require(pin.setdefault(key,value)==value, 'Different source '+key)
    return pin


def payout(folder, ref, setup):
    kg,dt = ref['kg'],ref['dt']
    cfg,m,_,_ = setup
    drive = cfg['drive']
    radius = drive['capstan_radius_m']
    available = cfg['cable']['available_length_each_m']
    path = cases.path(folder,kg,ref['policy'])
    raw = cases.MODELS[kg].cases.filename(path,'revised',dt).read_bytes()
    angles = duty.runs.filename(folder,kg,dt).read_bytes()
    require(sha256(raw).hexdigest()==ref['rawHash'] and sha256(angles).hexdigest()==ref['dutyHash'],
            'Unmatched motion or rotation history')
    result = json.loads(raw)['result']
    trip = result['trip']
    require(m.kg==kg==trip['kg'] and trip['gearKg']==ref['gearKg']==m.gearKg
            and not trip['stop'] and trip['end']==24 and trip['dt']==dt and ref['policy']=='slower',
            'Wrong trajectory')
    # Same sign convention as floor_return.run. The separate absolute
    # reading at 22 s checks the otherwise relative saved trace.
    _,start = cases.study.r.drive.standing(m,cfg,drive['tail_tension_n'])
    paid = [start]
    for _,angle,_,_ in json.loads(angles):
        paid.append(paid[-1]-radius*angle)
    trace = trip['trace']
    require(len(paid)==1+round(24/dt) and all(isfinite(p) and 0<p<=available for p in paid)
            and len(trace)==241 and all(abs(r['s']-i/10)<1e-10 for i,r in enumerate(trace)),
            'Missing or invalid lengths')
    error = max(abs((start-paid[round(r['s']/dt)])*1000-r['actualMm']) for r in trace)
    check = abs(1000*paid[round(22/dt)]-result['observed']['paidMm'])
    require(max(error,check)<1e-8, 'Unmatched line travel')
    return dict(kg=kg, dt=dt, steps=len(paid)-1, rawHash=ref['rawHash'], dutyHash=ref['dutyHash'],
                radiusM=radius, availableEachM=available, startPaidM=start, minPaidM=min(paid),
                maxPaidM=max(paid), minTick=paid.index(min(paid)), maxTick=paid.index(max(paid)),
                maxTraceErrorMm=error, readingErrorMm=check, riseMm=trip['stats']['maxRiseMm'])


def inventory(required):
    ledger = read(room.OUTPUT)
    require(ledger==room.report(), 'Different cost comparison')
    old, = [r for r in ledger['rows'] if r['drive']=='replacement' and
            r['rope']=='regular' and r['count']==0]
    short = read('project/system-inputs.json')['line']
    long = read('project/joint-inputs.json')['longStock']
    require('R074AA00' in short['name'] and 'R074AA06' in long['name']
            and short['gramsPerMetre']==82 and long['regularUsd']==old['lineUsd'],
            'Changed source or stock')
    full = round(long['feet']*.3048,6)
    small = round(short['stockFeet']*.3048,6)
    require(40<small<required<full,'Changed inventory cases')
    remainder = cents(old['listedNewUsd'])-cents(old['lineUsd'])
    delta = cents(read('project/nine-thermal.json')['price']['pairUsd'])-cents(old['driveUsd'])
    paid,preferred,stretch = [cents(ledger[k]) for k in ('paidUsd','preferredUsd','stretchUsd')]

    def amounts(new):
        total = paid+new
        return dict(listedNewUsd=new/100, listedWithPaidUsd=total/100,
                    preferredRoomUsd=(preferred-total)/100, stretchRoomUsd=(stretch-total)/100)

    result = []
    for stock,carried in ((full,required),(small,small),(small,40)):
        usd = long['regularUsd'] if stock==full else short['usd']
        new = remainder+cents(usd)
        result.append(dict(stockM=stock, carriedM=carried, lineUsd=usd,
                           oldShortfallM=round(max(0,required-stock),6),
                           lineKg=round(carried*short['gramsPerMetre']/1000,6),
                           **amounts(new), productPageDrive=amounts(new+delta)))
    return result


def report(folder):
    pin = sources()
    setups = {kg:cases.prepare(kg) for kg in (60,120)}
    rows = [payout(folder,r,setups[r['kg']]) for r in read(duty.OUTPUT)['rows']]
    require(sorted((r['kg'],r['dt']) for r in rows)==
            [(k,dt) for k in (60,120) for dt in (.00025,.0005)],'Incomplete replays')
    available, = {r['availableEachM'] for r in rows}
    costs = inventory(2*available)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin, rows=rows, costs=costs, paidUsd=read(room.OUTPUT)['paidUsd'],
                scope='One side of a symmetric short-model trajectory at solver ticks. '
                      'The shorter inventory examples only change accounting.',
                completeProjectUsd=None, completeNewUsd=None, requiredInventoryM=None,
                physicalFit=None, shorterMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
