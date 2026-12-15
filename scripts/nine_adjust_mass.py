"""Compare the four empty-mass assumptions at the tall drawing's adjusted location."""
import argparse
from hashlib import sha256
import json
from math import prod
from pathlib import Path

from scripts import nine_enclosure_mass as previous

ROOT,read,require = previous.ROOT,previous.read,previous.require
stock,offset = previous.stock,previous.offset
OUTPUT = 'project/nine-adjust-mass.json'
PAIR = 'project/nine-band-adjust.json'
SMALL = 'project/nine-small-catalogue.json'


def sources():
    pin = previous.sources()
    require(read(previous.OUTPUT)['sources']==pin,'Changed enclosure control')
    for k in (PAIR,SMALL,previous.OUTPUT,'scripts/nine_adjust_mass.py'):
        digest = sha256((ROOT/k).read_bytes()).hexdigest()
        require(pin.setdefault(k,digest)==digest,'Changed comparison '+k)
    return pin


def packing(data,boxes):
    volume = sum(prod(2*x for x in b['halfMm']) for b in boxes)/1e6
    require(abs(volume-data['results']['height']['litres'])<1e-10 and data['selected']=='height',
            'Different pair')
    small = read(SMALL)
    require([r['source'] for r in small['rows']]==['catalogueL','listingL'],'Changed labels')
    small_room = [volume*500-r['coveredMl'] for r in small['rows']]
    previous_labels = read(previous.PAIR)['comparisons']
    prices = read(previous.OUTPUT)['prices']
    labels = []
    for r in prices:
        label, = [v for v in previous_labels if v['basis']==r['name']]
        labels.append(dict(name=r['name'],addedKg=r['pairKg'],coveredL=label['coveredL'],
                           roomMl=(volume-label['coveredL'])*500))
    return dict(litres=volume,smallPairKg=small['pairKg'],smallRoomMl=small_room,
                smallPairUsd=small['pairUsd'],labels=labels)


def report():
    pin = sources()
    old,data = read(previous.OUTPUT),read(PAIR)
    boxes = data['chosen']['tall']
    comparisons = packing(data,boxes)
    additions = [0.,comparisons['smallPairKg']]+[r['addedKg'] for r in comparisons['labels']
                                                if r['addedKg'] is not None]
    require(additions==[0.,.28,.93,1.47],'Different prices or masses')
    pre = read(offset.SHIFT)['preMm']
    rows = []
    with stock.static.profile(120):
        base = stock.lighter('revised')
        edge = -1000*base[1].sole[0][1]
        ref = read(stock.OUTPUT)['static']
        for dt in offset.STEPS:
            p,_ = offset.example(dt)
            for added in additions:
                setup,v = previous.properties(base,p,pre,boxes,added)
                result = previous.trial(setup)
                expected = edge+((ref['heelMm']-edge)*p['totalKg']+1000*v['depthKgM'])/v['totalKg']
                require(abs(expected-result['heelMm'])<1e-8 and
                        abs(result['lowerKg']-v['lowerKg'])<1e-9 and result['upperKg']==ref['upperKg'],
                        'Changed first moment or mass')
                if added!=comparisons['smallPairKg']:
                    control, = [x for x in old['rows'] if x['dt']==dt and x['addedKg']==added]
                    _,original = previous.properties(base,p,pre,old['boxes'],added)
                    require(all(original[k]==control[k] for k in original) and
                            abs(result['heelMm']-control['heelMm'])<1e-9 and
                            v['depthKgM']==control['depthKgM'],'Lost fixed pair control')
                rows.append(dict(dt=dt,**v,heelMm=result['heelMm'],static=result))
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,rows=rows,boxes=boxes,controls=old['controls'],**comparisons,
                physicalFit=None,loadedMotion=None,installedKg=None,
                scope='Static sensitivity only on the tall 120 kg drawing. No geometry or motion '
                      'clearance implied. Catalogue comparisons use combined volume once.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
