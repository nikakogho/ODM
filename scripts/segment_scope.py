"""What equipment splits are arithmetically possible if one group stays on the upper segment?"""
import argparse
from hashlib import sha256
import json
from math import isclose
from pathlib import Path
from scripts import carried_mass

ROOT = Path(__file__).resolve().parents[1]


def hashes():
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in (
        'scripts/segment_scope.py','scripts/carried_mass.py','project/carried-mass.json',
        'project/carried-split.json','project/pack-offset.json')}


def bound(total,upper,lower):
    if not 0<upper<=total or not 0<=lower<=1:
        raise ValueError('Unexpected allocation')
    spare = total*(1-lower)-upper
    return dict(lowerFraction=lower,upperBudgetKg=round(total*(1-lower),6),
                remainingUpperKg=round(spare,6),possibleByMass=spare>=0)


def report():
    before = hashes()
    mass = json.loads((ROOT/'project/carried-mass.json').read_bytes())
    split = json.loads((ROOT/'project/carried-split.json').read_bytes())
    offset = json.loads((ROOT/'project/pack-offset.json').read_bytes())
    protocol = split['protocol']
    total = mass['retainedKg']
    if (mass!=carried_mass.report() or offset['retainedKg']!=total or
            offset['groupKg']!=mass['driveAndPowerKg'] or not isclose(total,
                offset['groupKg']+mass['otherRetainedKg'],abs_tol=1e-8)):
        raise ValueError('Changed ledger')
    fractions = sorted([protocol['archived_lower'],*protocol['alternatives']])
    if fractions!=[.4,.45,.5] or {r['lower'] for r in split['rows']}!=set(protocol['alternatives']):
        raise ValueError('Changed comparison')
    for row in split['rows']:
        target = protocol['person_lower']*row['kg']+row['lower']*total
        if row['equipment_kg']!=total or not isclose(target,row['masses']['lower_mass_kg'],abs_tol=1e-8):
            raise ValueError('Incompatible segment accounting')
    groups = {}
    for key in ('driveAndPowerKg','driveKg'):
        upper = mass[key]
        groups[key] = dict(fixedUpperKg=upper,maximumLowerFraction=round(1-upper/total,9),
                           cases=[bound(total,upper,f) for f in fractions])
    if before!=hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before,equipmentKg=total,groups=groups,measuredSplit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
