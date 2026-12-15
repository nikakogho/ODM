"""Compare the older eleven equipment slots with the current mass ledger. Geometry only."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from math import pi, prod
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/box-audit.json'
INPUTS = ('box-audit-inputs','layout-split','harness-room','packed-layout','light-balance',
          'joint-inputs','drive-inputs','stop-room-inputs','block-volume')


def sources():
    files = ['scripts/box_audit.py',*(f'project/{k}.json' for k in INPUTS)]
    return {f:sha256((ROOT/f).read_bytes()).hexdigest() for f in files}


def require(value,message):
    if not value:
        raise ValueError(message)


def fits(mm,slot):
    require(len(mm)==len(slot)==3 and min(*mm,*slot)>0,'Invalid box')
    return any(all(a<=b for a,b in zip(order,slot)) for order in permutations(mm))


def litres(mm):
    return prod(mm)/1e6


def compare(data):
    dims = data['box-audit-inputs']
    ledger = data['layout-split']['ledger']
    current = data['harness-room']
    gear = current['carriedKg']
    joint,drive = data['joint-inputs'],data['drive-inputs']
    brake = dims['brake']
    require(joint['actuator']['name'].startswith(dims['drive']['name']) and
            joint['pack']['source']==dims['power']['source'] and
            joint['longStock']['catalogue']==dims['line']['source'] and
            drive['limiter']['source']==dims['limiter']['source'] and
            data['stop-room-inputs']['catalogue'].split('#')[0]==brake['source'].split('#')[0],
            'Recheck equipment identities')
    require(gear['drivePair']==2*joint['actuator']['grams']/1000 and
            gear['limiterPair']==2*drive['limiter']['kg'] and gear['power']==ledger['powerKg'] and
            gear['line']==current['carriedM']*drive['illustrativeGramsPerM']/1000==ledger['lineKg'] and
            round(ledger['frameKg']+ledger['rollersKg'],6)==gear['support'],'Changed mass assumptions')
    layouts = data['packed-layout']['rows']
    items = layouts[0]['items']
    keys = Counter(x['key'] for x in items)
    require(keys==dict(motor=2,gear=2,limiter=2,brake=2,power=1,controller=1,other=1),'Changed old boxes')
    slots = {x['key']:x['mm'] for x in items}
    require(len(layouts)==2 and all(Counter(x['key'] for x in row['items'])==keys and
            all(sorted(x['mm'])==sorted(slots[x['key']]) for x in row['items']) for row in layouts),
            'Inconsistent slots')
    old_kg = [round(sum(x['kg'][i] for x in items),5) for i in (0,1)]
    require(old_kg==[23.26,23.46],'Archived masses changed')
    old = data['light-balance']['geometry']
    failed = {str(n):sorted(x['profile'] for x in old if x['mesh']==n and x['boxes']) for n in (28,56)}
    profiles = [{x['profile'] for x in old if x['mesh']==n} for n in (28,56)]
    require(len(old)==26 and len(profiles[0])==13 and profiles[0]==profiles[1] and
            failed['28']==failed['56'] and len(set(failed['28']))==12,'Lost earlier crossings')
    viewer = data['block-volume']
    require(round(2*litres(viewer['viewerMm']),8)==viewer['pairLitres'],'Changed viewer')
    boxes = {}
    def add(key,count,mm,basis,replaces):
        boxes[key] = dict(quantity=count,mm=mm,basis=basis,litres=round(count*litres(mm),8),
                          replaces=replaces,oldFits=[name for name,size in slots.items() if fits(mm,size)],
                          viewerFit=fits(mm,viewer['viewerMm']),
                          oldByVolume=sum(litres(mm)<=litres(x['mm']) for x in items))
    add('drive',2,dims['drive']['mm'],'product',['motor','gear'])
    add('brake',2,[brake['diameterD6mm']]*2+[brake['heightHmm']],'bodyOnly',['brake'])
    add('power',1,[round(x*25.4,3) for x in dims['power']['inches']],'approximate',['power'])
    for name in ('limiter','controller','other'):
        add(name,keys[name],slots[name],'assumed',[name])
    require(Counter(s for b in boxes.values() for s in b['replaces'])==Counter(list(slots)),
            'Missing or duplicate old function')
    def volume(names):
        return round(sum(boxes[k]['litres'] for k in names),8)
    named = volume(['drive','brake','power'])
    assumed = volume(['limiter','controller','other'])
    total = volume(boxes)
    source, = [r for r in data['stop-room-inputs']['examples'] if r['name']==brake['name']]
    mass = {k:round(2*source[k+'Kg'],6) for k in ('catalogue','listing')}
    cases = {}
    for c in ledger['cases']:
        if c['name']!=brake['name']:
            continue
        require(c['source'] not in cases and c['pairKg']==mass.get(c['source']),
                'Brake mass does not match source')
        upper = gear['drivePair']+gear['power']+gear['electronics']+gear['limiterPair']+c['pairKg']
        below = gear['line']+ledger['rollersKg']
        allocated = round(upper+ledger['frameKg']+below,5)
        require(round(ledger['totalKg']-allocated,5)==c['customRoomKg'] and
                round(ledger['totalKg']-ledger['layouts']['prior']-upper-ledger['frameKg'],5)==c['upperRoomKg']
                and round(ledger['totalKg']-allocated-ledger['wornKg'],5)==c['wornRoomKg'],
                'Unreconciled segment mass')
        cases[c['source']] = dict(brakePairKg=c['pairKg'],boxedAllowanceKg=round(upper,5),
                                  beforeHarnessKg=allocated,upperRoomKg=c['upperRoomKg'],
                                  withReferenceRoomKg=c['wornRoomKg'])
    require(set(cases)=={'catalogue','listing'},'Missing brake comparison')
    line_l = pi*(dims['line']['diameterMm']/2)**2*current['carriedM']/1000
    return dict(checked=dims['checked'],brake=brake['name'],oldSlots=slots,oldKg=old_kg,
                oldLitres=round(sum(litres(x['mm']) for x in items),8),oldCrossingProfiles=len(failed['28']),
                viewerMm=viewer['viewerMm'],viewerLitres=viewer['pairLitres'],boxes=boxes,
                productLitres=named,assumedLitres=assumed,boxLitres=total,boxCount=sum(x['quantity'] for x in boxes.values()),
                lineM=current['carriedM'],nominalLineLitres=round(line_l,8),cases=cases,
                unboxedKg=dict(frame=ledger['frameKg'],rollers=ledger['rollersKg'],line=gear['line'],
                               customHarness=ledger['customKg']),lineStorageLitres=None,installedLitres=None,
                installedKg=None,fitVerified=None)


def report():
    pin = sources()
    result = compare({name:json.loads((ROOT/f'project/{name}.json').read_bytes()) for name in INPUTS})
    require(sources()==pin,'Inputs changed')
    return dict(sources=pin,**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
