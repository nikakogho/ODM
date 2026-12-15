"""Audit signed DC flow on revised returns and separate the priced component assumptions."""
import argparse
from hashlib import sha256
import json
from math import pi
from pathlib import Path

from scripts import nine_power_cases as cases

b,study,require = cases.b,cases.study,cases.require
OUTPUT = 'project/nine-power.json'
FIELDS = ('project/nine-power-inputs.json','project/carried-mass.json','scripts/n03_package.py',
          'scripts/carried_mass.py','scripts/nine_power.py')


def sources():
    return {**cases.sources(),**{k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in FIELDS}}


def allowances(ledger,weights,carried):
    parts = {r['label']:r for r in carried['driveAndPowerEntries']}
    for key,label in [('controller','Controller and cooling allowance'),
                      ('otherElectronics','Other electrical allowance')]:
        item = parts[label]
        require(item['basis']=='allocated' and item['kg']==ledger['shared'][key]['kg'],
                'Changed electronics allowance')
    combined = ledger['shared']['controller']['kg']
    pack = ledger['shared']['power']['kg']
    rows = []
    for reason in ('maker','technical'):
        for case in weights['scenarios'][reason]:
            upper = case['upperLeftKg']
            total = case['withReferenceLeftKg']
            rows.append(dict(basis=reason,pairKg=case['pairKg'],upperKg=upper,overallKg=total,
                             upperIfRemovedKg=[round(v+combined,6) for v in upper],
                             overallIfRemovedKg=[round(v+combined,6) for v in total],
                             maxPackForUpperKg=round(pack+upper[0],6),
                             maxPackIfRemovedKg=round(pack+upper[0]+combined,6)))
    return dict(controllerAndCoolingKg=combined,otherElectricalKg=ledger['shared']['otherElectronics']['kg'],
                assumedPackKg=pack,creditedKg=0,verifiedOverlapKg=None,rows=rows)


def verify(row,job):
    kg,name,dt,_ = job
    require((row['kg'],row['shape'],row['dt'])==(kg,name,dt),'Wrong case')
    ref = cases.reference(kg,name,dt)
    require(row['traceHash']==ref['traceHash'] and ref['stop'] is None and ref['endS']==24,
            'Reference mismatch')
    halves = row['phases']
    require(len(halves)==2 and all(h['steps']==round(12/dt) and
            0<=h['belowMinusOneWSteps']<=h['negativeSteps']<=h['steps'] and
            h['negativeS']==dt*h['negativeSteps'] and
            (h['negativeSteps']>0)==(h['minA']<0)==(h['minW']<0)==(h['returnedJ']>0) and
            h['minV']>0 and h['maxA']>=h['minA'] and h['drawJ']>=0 for h in halves),
            'Signed window mismatch')
    stats = ref['stats']
    max_amps = max(max(abs(t['minA']),abs(t['maxA'])) for t in halves)
    draw = sum(t['drawJ'] for t in halves)
    back = sum(t['returnedJ'] for t in halves)
    require(max_amps==stats['maxBusA'] and abs(draw-back-row['netJ'])<1e-6 and
            abs(row['packJ']-row['netJ']-row['lossJ'])<1e-6 and
            row['packJ']==ref['last']['packJ'] and row['lossJ']>=0,'Energy mismatch')
    d = row['model']
    return dict(row,maxBusA=max_amps,drawWh=draw/3600,reverseWh=back/3600,
                peakPhaseA=stats['maxCurrentA'],maxRpm=stats['maxSpeed']*30/(pi*d['radiusM']),
                lineOnlyNm=max(d['tailN'],abs(stats['maxPullN']-d['tailN']))*d['radiusM'])


def report(folder):
    pin = sources()
    require(b.read(folder/'identity.json')==cases.sources(),'Stale replays')
    rows = []
    for kg,name in cases.PAIRS:
        for dt in study.STEPS:
            job = kg,name,dt,1.9
            path = study.f.filename(folder,job)
            rows.append(verify(b.read(path),job))
    model = rows[0]['model']
    require(all(row.pop('model')==model for row in rows),'Different model parameters')
    spec = b.read(FIELDS[0])
    joint = b.read('project/joint-inputs.json')
    ledger = b.read('project/nine-ledger.json')
    drive,pack = spec['pricedDrive'],spec['pricedPack']
    require(joint['actuator']['source']==drive['source'] and joint['pack']['source']==pack['source']
            and pack['capacityAh']*pack['nominalV']==pack['wh']==joint['pack']['wh']
            and pack['weightOverLb']==joint['pack']['overLb'] and
            ledger['boxedDrive']==drive['name'] and ledger['pricedPackNominalAh']==pack['capacityAh'],
            'Changed pricing scope')
    require(all((r['motor'],r['ratio'],r['packAh'])==(model['motor'],model['ratio'],model['capacityAh'])
                for r in ledger['engine']) and drive['ratio']!=model['ratio'] and
            pack['parallel']!=model['parallel'] and pack['capacityAh']!=model['capacityAh'],
            'Revisit substitution')
    mass = allowances(ledger,b.read(cases.weights.OUTPUT),b.read(FIELDS[1]))
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,model=model,priced=spec,rows=rows,mass=mass,
                pricedTrajectory=None,pricedEnergyWh=None,compatible=None,completeCostUsd=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
