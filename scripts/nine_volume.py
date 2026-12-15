"""Compare the nine occupied proxies to ideal nominal line cylinders."""
import argparse
from hashlib import sha256
import json
from math import isfinite, pi, prod
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'project/nine-volume.json'
FILES = ('box-audit-inputs','box-audit','nine-boxes','block-volume','nine-line-cost','nine-stock')


def read(path):
    return json.loads((ROOT/path).read_bytes())


def sources():
    paths = ['project/'+key+'.json' for key in FILES]+['scripts/nine_volume.py']
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def cylinder(diameter_mm,metres):
    if not (isfinite(diameter_mm) and diameter_mm>0 and isfinite(metres) and metres>=0):
        raise ValueError('Invalid nominal cylinder')
    return pi*(diameter_mm/2)**2*metres*1000/1e6


def reserve(diameter,carried,run):
    # One symmetric paid length for each side. Purchased excess stays off the model.
    a,z = run['minPaidM'],run['maxPaidM']
    if not 0<a<=z<=carried/2:
        raise ValueError('Changed active span or inconsistent inventory')
    return dict(kg=run['kg'],dt=run['dt'],minL=cylinder(diameter,carried-2*z),
                maxL=cylinder(diameter,carried-2*a))


def report():
    pins = sources()
    inputs,audit,boxes,legacy,duty,stock = [read('project/'+k+'.json') for k in FILES]
    diameter = inputs['line']['diameterMm']
    items = boxes['layouts']['flat']['items']
    remaining = [(k,sorted(v['mm'])) for k,v in audit['boxes'].items() for _ in range(v['quantity'])]
    for item in items:
        remaining.remove((item['key'],sorted(item['mm'])))
    occupied = sum(prod(i['mm']) for i in items)/1e6
    if (remaining or len(items)!=9 or abs(occupied-audit['boxLitres'])>1e-8 or
            audit['lineStorageLitres'] is not None or boxes['unboxedKg']['line']!=4.1 or
            abs(cylinder(diameter,audit['lineM'])-audit['nominalLineLitres'])>1e-8):
        raise ValueError('Changed box or storage audit')
    drum, = [r for r in legacy['entries'] if r['label']=='Drum estimate']
    if drum['qty']*prod(drum['mm'])/1e6!=drum['litres']:
        raise ValueError('Changed archived placeholders')
    if sorted((r['kg'],r['dt']) for r in duty['rows'])!=[
            (kg,dt) for kg in (60,120) for dt in (.00025,.0005)]:
        raise ValueError('Missing short-body reference')
    rows = []
    for cost,base in zip(duty['costs'],stock['rows'],strict=True):
        length = cost['carriedM']
        if length!=base['stockM'] or cost['stockM']<length or cost['lineKg']!=base['lineKg']:
            raise ValueError('Unmatched inventory')
        full = cylinder(diameter,length)
        samples = [reserve(diameter,length,r) for r in duty['rows']]
        rows.append(dict(carriedM=length,purchasedM=cost['stockM'],fullL=full,
                         pctOfBoxes=100*full/occupied,perfectSumL=occupied+full,
                         minReserveL=min(r['minL'] for r in samples),
                         maxReserveL=max(r['maxL'] for r in samples),samples=samples))
    if sources()!=pins:
        raise ValueError('Changed inputs')
    return dict(sources=pins,diameterMm=diameter,boxCount=len(items),boxesL=occupied,
                oldDrumPairL=drum['litres'],rows=rows,installedL=None,storageL=None,
                availableSpaceL=None,physicalFit=None,requiredM=None,
                scope='Nominal circular cylinders with no voids. Conditional reserve subtracts '
                      'two equal active spans on the archived short model. No storage location assumed.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
