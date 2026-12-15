"""Reconcile nominal mass and first moments with the archived sagittal replays."""
import argparse
from hashlib import sha256
import json
from math import fsum
from pathlib import Path

from scripts import nine_rows as layout

ROOT, read, require = layout.ROOT, layout.read, layout.require
OUTPUT = 'project/nine-lateral.json'
MOTION = ('nine-row-motion','nine-row-heavy-motion','nine-tall-motion')
FILES = (*MOTION,'nine-turn-joint','nine-ledger','nine-rows','joint-cost',
         'layout-split','nine-boxes','drive-inputs')


def sources():
    # Keep direct inputs compact while checking each upstream archive on disk.
    pins = {}
    paths = ['scripts/nine_lateral.py']
    for name in FILES:
        path = 'project/'+name+'.json'
        paths.append(path)
        for key,digest in read(path).get('sources',{}).items():
            require(pins.setdefault(key,digest)==digest,'Conflicting input '+key)
    for key,digest in pins.items():
        require(sha256((ROOT/key).read_bytes()).hexdigest()==digest,'Changed input '+key)
    return {key:sha256((ROOT/key).read_bytes()).hexdigest() for key in paths}


def report():
    pin = sources()
    data = {name:read('project/'+name+'.json') for name in FILES}
    ledger = data['nine-ledger']
    split = data['layout-split']['ledger']
    nominal = data['nine-rows']['gearKg']['nominal']
    parts,mass = layout.stance.depth.inventory()
    kit = layout.geometry('LBD',10)
    boxes = [dict(key=item['key'],kg=w,xMm=item['centre'][0])
             for item,(w,_,_) in zip(kit,parts,strict=True)]
    require(len(kit)==9 and data['nine-turn-joint']['stepMm']==10 and
            all(item['index']==i for i,item in enumerate(kit)), 'Changed fit comparison')
    moment = [fsum(item['centre'][axis]*w for item,(w,_,_) in zip(kit,parts,strict=True))
              for axis in range(3)]
    line = data['joint-cost']['carriedM']
    density = data['drive-inputs']['illustrativeGramsPerM']
    lower = split['lineKg']+split['rollersKg']+split['oldHarnessKg']
    require(line*density/1000==split['lineKg']==ledger['shared']['line']['kg']
            and abs(lower-split['layouts']['prior'])<1e-10,'Changed lower allocation')
    unplaced = dict(carriedM=line,gramsPerM=density,lineKg=split['lineKg'],
                    rollersKg=split['rollersKg'],harnessAllowanceKg=split['oldHarnessKg'],
                    lowerBeforeFrameKg=lower,storedLineCentre=None,storedLineEnvelope=None)
    rows = []
    for frame in ledger['frames']:
        kg,shape = frame['kg'],frame['shape']
        if kg not in (60,120) or shape not in ('short','tall'):
            continue
        runs = [r for name in MOTION if data[name]['shape']==shape for r in data[name]['rows']
                if r['case']=='revised' and r.get('kg',data[name].get('kg'))==kg]
        require(sorted(r['dt'] for r in runs)==[.00025,.0005],'Incomplete replay pair')
        body,plane = runs[0]['body'],runs[0]['planeMm']
        require(all(r['body']==body and r['gearKg']==nominal and
                    (r['order'],r['stepMm'],r['planeMm'])==('LBD',10,plane)
                    for r in runs),'Changed model')
        low,high = body['lowerKg']-.55*kg,body['upperKg']-.45*kg
        require(abs(low-lower-frame['frameKg'])<1e-9 and abs(low+high-nominal)<1e-9
                and abs(high-mass-frame['unassignedUpperKg'])<1e-9
                and abs(body['movingKg']-kg-nominal)<1e-9,'Unmatched segment masses')
        # The torso and residual allowance share a 280 mm centre. The plane
        # translates only the box depth. This is a first-moment comparison.
        upper = body['upperKg']
        expected = [(moment[1]+280*(upper-mass))/upper,(moment[2]-plane*mass)/upper]
        require(all(abs(1000*x-y)<1e-8 for x,y in zip(body['upperCentre'][1:],expected,strict=True))
                and body['upperCentre'][0]==body['lowerCentre'][0]==0.,'Changed body centres')
        rows.append(dict(shape=shape,kg=kg,planeMm=plane,frameKg=frame['frameKg'],
                         upperGearKg=high,lowerGearKg=low,unassignedUpperKg=high-mass,
                         modelXmm=0.,ifRemainderCentredXmm=moment[0]/(kg+nominal),
                         stops=[r['summary']['stop'] for r in sorted(runs,key=lambda r:r['dt'])]))
    require(len(rows)==4 and pin==sources(),'Changed comparison')
    return dict(sources=pin,gearKg=nominal,boxes=boxes,boxedKg=mass,
                lateralKgMm=moment[0],boxedXmm=moment[0]/mass,inventory=unplaced,rows=rows,
                actualCentre=None,lateralBalance=None,installedMass=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
