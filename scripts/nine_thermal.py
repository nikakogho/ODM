"""Conditional fixture mass and independent net-mass sensitivity for the hip study."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_hip_joint as joint, nine_cost_room as room

ROOT, read, require, fit = joint.ROOT, joint.read, joint.require, joint.fit
OUTPUT = 'project/nine-thermal.json'
SPEC = 'project/nine-thermal-inputs.json'
DRIVE = 'project/joint-inputs.json'


def sources():
    pins = joint.sources()
    require(pins == read(joint.OUTPUT)['sources'], 'Changed hip study')
    for name in (SPEC, DRIVE, joint.OUTPUT, room.OUTPUT, 'scripts/nine_thermal.py'):
        digest = sha256((ROOT/name).read_bytes()).hexdigest()
        require(pins.setdefault(name, digest) == digest, 'Conflicting source')
    for name,digest in room.sources().items():
        require(pins.setdefault(name, digest) == digest, 'Different cost source')
    return pins


def add(f, kg, y, z):
    """Add a net pair mass at common y and z in the translated box group."""
    require(kg >= 0, 'Expected additional mass')
    return replace(f, gear=f.gear+kg, carried_above=f.carried_above+kg,
                   box_mass=f.box_mass+kg, y=f.y+kg*y, z=f.z+kg*z)


def slopes(spec):
    values = list(spec['densityKgM3'].values())
    count = spec['hypotheticalCount']
    plates = []
    for p in read(DRIVE)['actuator']['plateCases']:
        volume = count*p['widthMm']*p['heightMm']/1e9
        plates.append(dict(**p, pairKgPerMm=[volume*rho for rho in (min(values),max(values))],
                           thicknessMm=None, plateKg=None, priceUsd=None))
    return plates


def price(spec):
    ledger = read(room.OUTPUT)
    require(ledger == room.report(), 'Changed price basis')
    unit = room.cents(spec['moduleUnitUsd'])
    examples = {r['count']:r for r in ledger['rows']
                if r['drive']=='replacement' and r['rope']=='regular'}
    old, = {room.cents(r['driveUsd']) for r in examples.values()}
    delta = 2*unit-old
    def revised(row):
        new = room.cents(row['listedNewUsd'])+delta
        total = new+room.cents(ledger['paidUsd'])
        return dict(listedNewUsd=new/100, listedWithPaidUsd=total/100,
                    preferredRoomUsd=(room.cents(ledger['preferredUsd'])-total)/100,
                    stretchRoomUsd=(room.cents(ledger['stretchUsd'])-total)/100)
    return dict(unitUsd=unit/100, pairUsd=2*unit/100, deltaUsd=delta/100,
                custom=revised(examples[0]), twoAndMeasurement=revised(examples[2]['withMeasurement']))


def report(folder, cache=None):
    pin = sources()
    spec = read(SPEC)
    sample, blocked, masks = joint.shapes(folder, cache)
    clear = set(range(len(sample))) - blocked - masks['bow']
    prior = [r for r in read(joint.OUTPUT)['rows'] if r['variant']=='bow']
    require(len(sample)==128 and len(clear)==sum(r['geometryClear'] for r in prior),
            'Different geometry mask')
    layout = fit.rows.geometry('LBD',10)
    a,b = [item['centre'] for item in layout if item['key']=='drive']
    require(a[1:]==b[1:] and a[0]==-b[0], 'Different mass centres')
    y,z = a[1]/1000,a[2]/1000
    source,_ = fit.rows.stance.templates()
    frames = {k:fit.rows.moved(group,fit.rows.shift(layout,k)) for k,group in source.items()}
    rows = []
    for mass in spec['extraKg']:
        passed = {}
        for pack in fit.PACKS:
            variants = [add(f, mass, y, z) for f in frames[pack]]
            require(len(variants)==9, 'Missing frame')
            passed[pack] = {i for i in clear if fit.joint([
                fit.bounds(f,sample[i]['profile']['stature'], sample[i]['planeMm'])
                for f in variants]) == 60}
        passed['both'] = passed['nominal'] & passed['allowance']
        if mass == 0:
            original = passed
            for j,group in enumerate(('original','next')):
                old, = [r for r in prior if r['group']==group]
                for key,ids in passed.items():
                    require(len(ids & set(range(j*64,(j+1)*64))) == old['cases'][key]['allClear'],
                            'Changed standing control')
        counts = {k:len(ids) for k,ids in passed.items()}
        rows.append(dict(extraKg=mass, **counts, lost=len(original['both']-passed['both']),
                         gained=len(passed['both']-original['both'])))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin, geometryClear=len(clear), drawings=len(sample), wearerKg=[60,120],
                centreMm=[a,b], plates=slopes(spec), rows=rows, price=price(spec),
                coolingRequired=None, physicalFit=None, loadedMotion=None, completeProjectUsd=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--cache',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(args.folder,args.cache)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
