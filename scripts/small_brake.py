"""Compare published mass, body span, rating type and partial cost on one basis."""
import argparse
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from scripts import harness_room as room

ROOT,cents = room.ROOT,room.cents
OUTPUT = 'project/small-brake.json'


def report():
    files = ('project/small-brake-inputs.json',room.OUTPUT,'project/joint-inputs.json',
             'project/box-audit.json','project/lower-stop.json','scripts/small_brake.py')
    pin = {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files}
    spec,study,joint,boxes,stop = (json.loads((ROOT/k).read_bytes()) for k in files[:-1])
    if room.report()!=study or study['examples'][0]['name']!=spec['base']:
        raise ValueError('Recheck prior budget')
    control = study['examples'][0]
    nm = stop['rows'][-1]['limitNm']
    width = boxes['boxes']['brake']['mm'][0]
    if width!=150 or nm!=32:
        raise ValueError('Recheck drawing and intervention')
    paid,goal,stretch,drive = [cents(study[k]) for k in
                               ('paidUsd','preferredUsd','stretchUsd','drivePairUsd')]
    fx = Decimal(joint['fx']['usdPerEur'])
    rows = []
    for item in spec['examples']:
        unit = item['unitEur']
        pair = None if unit is None else cents(Decimal(str(unit))*2*fx)
        costs = {k:room.cost(cents(v['newUsd']),pair,paid,goal,stretch,drive)
                 for k,v in study['base'].items()}
        weights = {k:room.mass(dict(pairKg=2*v),study['upperKg'],study['lowerKg'])
                   for k,v in [('catalogue',item['kg']),('listing',item['sellerKg'])] if v is not None}
        mass = weights['catalogue']
        flags = []
        if item['definition']!='dynamic':
            flags.append('holding')
        elif item['nm']<nm:
            flags.append('lowerRating')
        if item['spanMm']>=width:
            flags.append('span')
        if mass['upperRoomKg']<0:
            flags.append('upperAllocation')
        rows.append(dict(name=item['name'],definition=item['definition'],nm=item['nm'],
                         spanMm=item['spanMm'],weights=weights,costs=costs,flags=flags,
                         pairUsd=None if pair is None else pair/100,
                         savingUsd=None if pair is None else (cents(control['pairUsd'])-pair)/100))
    if any(rows[0][k]!=control[k] for k in ('costs','weights','pairUsd')):
        raise ValueError('Original cost or mass changed')
    base = cents(study['base']['regular']['withPaidUsd'])
    return dict(sources=pin,checked=spec['checked'],fx=joint['fx'],paidUsd=paid/100,
                preferredRoomBeforePairUsd=(goal-base)/100,stretchRoomBeforePairUsd=(stretch-base)/100,
                priorCapNm=nm,priorShapeMm=width,rows=rows,
                smallerAtPriorRating=[v['name'] for v in rows if not v['flags']],
                installedKg=None,completeNewUsd=None,completeProjectUsd=None,hardwareVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(data,indent=2,allow_nan=False)+'\n')
