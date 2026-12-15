"""Use nominal catalogue capacities as sensitivities for the line volume study."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_volume as volume

ROOT, read = volume.ROOT, volume.read
OUTPUT = 'project/nine-packspace.json'
INPUT = 'project/nine-packspace-inputs.json'


def sources():
    pin = volume.sources()
    if pin != read(volume.OUTPUT)['sources']:
        raise ValueError('Different volume inputs')
    for name in (volume.OUTPUT, INPUT, 'project/budget-preferences.json',
                 'project/budget.json', 'scripts/nine_packspace.py'):
        pin[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pin


def report():
    pin = sources()
    baseline = read(volume.OUTPUT)
    if volume.report()!=baseline or baseline['storageL'] is not None:
        raise ValueError('Changed cylinder comparison')
    line = read('project/nine-line-cost.json')
    prior, = [v for v in line['costs'] if v['carriedM']==50]
    prefs = read('project/budget-preferences.json')
    paid = round(100*line['paidUsd'])
    before = round(100*prior['listedNewUsd'])
    if (paid!=round(100*read('project/budget.json')['paid']) or
            before+paid!=round(100*prior['listedWithPaidUsd']) or not prefs['includesPastSpending']):
        raise ValueError('Changed cost scope')
    examples = []
    for item in read(INPUT)['examples']:
        if item['diameterMm']!=baseline['diameterMm'] or min(item['metres'],item['litres'])<=0:
            raise ValueError('Need the same nominal diameter and positive capacities')
        ideal = volume.cylinder(item['diameterMm'],item['metres'])
        factor = item['litres']/ideal
        projects = [dict(carriedM=r['carriedM'], minL=r['minReserveL']*factor,
                         maxL=r['maxReserveL']*factor) for r in baseline['rows']]
        # This independent price sensitivity adds a whole item, never a
        # fraction of one or a second charge for the inventoried line.
        cost = None
        if item['usd'] is not None:
            new = before+round(100*item['usd'])
            total = new+paid
            cost = dict(listedNewUsd=new/100, listedWithPaidUsd=total/100,
                        preferredRoomUsd=(round(100*prefs['preferredTotal'])-total)/100,
                        stretchRoomUsd=(round(100*prefs['stretchTotal'])-total)/100)
        examples.append(dict(**item,idealL=ideal,factor=factor,projects=projects,oneBag=cost))
    if pin!=sources():
        raise ValueError('Inputs changed during comparison')
    return dict(sources=pin,examples=examples,paidUsd=paid/100,baseNewUsd=before/100,
                scope='Nominal capacity divided by the nominal line cylinder. Each multiplier '
                      'is a separate sensitivity applied once to both sides combined. '
                      'Prices add one whole example to the 50 m ledger without asserting fit.',
                installedKg=None, installedL=None, efficiency=None, physicalFit=None,
                completeProjectUsd=None, completeNewUsd=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    output = report()
    with args.output.open('x',encoding='utf8',newline='\n') as target:
        json.dump(output,target,indent=2,allow_nan=False)
        target.write('\n')
