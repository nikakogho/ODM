"""Isolate rear-plane adjustment on the revised short 60 kg static model."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
from unittest.mock import patch

from scripts import nine_preload as prior

b, load, pack, require = prior.b, prior.load, prior.pack, prior.require
drive = prior.drive
CONTROL = 155
PLANES = (140, 145, 150, 155, 160, 165, 175)
PAIR = 8.56
OUTPUT = 'project/nine-depth.json'


def sources():
    pin = prior.sources()
    require(b.read(prior.OUTPUT)['sources'] == pin, 'Changed tensioned reference')
    return {**pin, **{k: sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (prior.OUTPUT, 'scripts/nine_depth.py')}}


def prepare():
    cfg, base, tips, _ = load.study.transfer(60, 'short')
    heavy = load.with_mass(base, load.brake_position('short'), PAIR-7)
    m = pack.with_pack(heavy, pack.pack_position('short'), pack.pack_mass())
    saved, = [r for r in b.read(pack.OUTPUT)['rows']
              if (r['kg'],r['shape'],r['pairKg']) == (60,'short',PAIR)]
    require(saved['gearKg'] == m.gearKg and saved['upperKg'] == m.upperMass
            and saved['upper'] == list(m.upper) and abs(saved['lowerKg'] + m.upperMass
            - m.weight/m.gravity) < 1e-9, 'Changed reference mass or centre')
    return cfg, m, tips


def inventory():
    # Rebuild the nine signed first moments from their individual box centres.
    items = b.read('project/nine-boxes.json')['layouts']['flat']['items']
    gear = b.read('project/harness-room.json')['carriedKg']
    electronics = b.read('project/packed-layout.json')['rows'][0]['items']
    masses = {x['key']: x['kg'][0] for x in electronics if x['key'] in ('controller','other')}
    masses.update(limiter=gear['limiterPair']/2, drive=gear['drivePair']/2,
                  brake=PAIR/2, power=pack.pack_mass())
    parts = [(masses[item['key']], *item['centre'][1:]) for item in items]
    total = sum(w for w,_,_ in parts)
    delta = PAIR - 7 + pack.pack_mass() - pack.ALLOWANCE
    require(len(parts) == 9 and abs(total-b.inventory()['boxKg']-delta) < 1e-10,
            'Wrong equipment group')
    return parts, total


def moved(model, plane):
    """Positive plane increments translate the nine upper boxes toward negative z."""
    require(plane in PLANES, 'Unknown drawing setting')
    parts, total = inventory()
    height, depth = model.upper
    centre = (height, depth - total*(plane-CONTROL)/1000/model.upperMass)
    # The wearer and remaining upper allowance keep the old 280 mm centre.
    y = (model.upperMass-total)*.28 + sum(w*v/1000 for w,v,_ in parts)
    z = sum(w*(v-plane)/1000 for w,_,v in parts)
    require(abs(y-model.upperMass*centre[0]) < 1e-10 and abs(z-model.upperMass*centre[1]) < 1e-10
            and hypot(y,z)*model.gravity < model.spring, 'Incorrect moment or ambiguous torso root')
    return replace(model, upper=centre)


def row(cfg, m, tips, original, plane, location, length, support, dx):
    heel = load.d.n.start(m)
    tail = cfg['drive']['tail_tension_n']
    try:
        zero = m.balance(0.)
    except ValueError as exc:
        if 'different signs' not in str(exc) or heel >= 0:
            raise
        entry = 'no flat start'
    else:
        require(zero['mode'] == 'flat' and heel > 0, 'Unexpected unloaded pivot')
        entry = 'flat'
    # The direct tensioned pose and full-support endpoint are evaluated even
    # if the original zero-pull entry cannot reach the first one.
    share = support/m.weight
    q = drive.slip.advance(m, share, .3, location)
    paid, pull, _ = drive.prior.equal.line.measure(m, q, share, cfg['cable'], dx)
    require(q['mode'] == 'flat' and q['direction'] == 0 and abs(paid-length) < 1e-9
            and abs(pull-tail) < 1e-7, 'Changed direct stance')
    if entry == 'flat':
        start, regular = drive.standing(m, cfg, tail)
        require(abs(regular-paid) < 1e-9 and all(abs(q[k]-start[k]) < 1e-8
                for k in ('ground','contact','horizontal','z')), 'Regular start disagrees')
    linear, angular = prior.validate(original, cfg, m, tips, q, share)
    end = load.d.n.endpoint(m, 0.)
    require(abs(end['lower'] - m.balance(1., span=.08)['lower']) < 1e-8
            and abs(end['lower'] - end['upper']) < m.limit, 'Full support mismatch')
    end_linear, end_angular = prior.validate(original, cfg, m, tips, dict(end, horizontal=0.), 1.)
    return dict(planeMm=plane, shiftMm=plane-CONTROL, upper=m.upper,
                heelMm=heel, entry=entry, loadedHeelMm=1000*(q['z']+q['contact']-location),
                paidM=paid, pullN=pull, groundN=q['ground'], horizontalN=q['horizontal'],
                wallN=sum(q['rows']), linear=linear, angular=angular,
                flatRad=[m.flat, m.torso(m.flat)], loadedRad=[q['lower'], q['upper']],
                endRad=[end['lower'], end['upper']], fullShare=b.share(end), fullRowsN=end['rows'],
                endLinear=end_linear, endAngular=end_angular)


def report():
    pin = sources()
    settings = b.inventory()['planesMm']
    require(len(settings) == 13 and tuple(sorted(set(settings.values()))) == PLANES
            and settings['short'] == CONTROL, 'Changed adjustment sample')
    cfg, model, tips = prepare()
    baseline, = [r for r in b.read(prior.OUTPUT)['rows']
                 if r['pairKg'] == PAIR and r['gearKg'] == model.gearKg]
    full, = [r for r in b.read(pack.OUTPUT)['rows']
             if (r['kg'],r['shape'],r['pairKg']) == (60,'short',PAIR)]
    ref, length = drive.standing(model, cfg, cfg['drive']['tail_tension_n'])
    location, support = drive.slip.location(model, ref), model.weight-ref['ground']
    floor = prior.p.pitch.floor
    dx = floor.frame.g.a.base.trial.reference(60)['ends'][0][0] - cfg['geometry']['left_eye_lower_local_m'][0]
    original, shapes = load.reference(), floor.shapes()
    with patch.object(floor, 'shapes', lambda: shapes):
        rows = [row(cfg, moved(model, plane), tips, original, plane, location, length, support, dx)
                for plane in PLANES]
    control, = [r for r in rows if r['planeMm'] == CONTROL]
    require(control['entry'] == baseline['entry'] and abs(control['fullShare']-full['fullShare']) < 1e-8
            and all(abs(control[k]-baseline[k]) < 1e-7 for k in
                    ('heelMm','loadedHeelMm','pullN','groundN','horizontalN','wallN')),
            'Lost static control')
    require(pin == sources(), 'Changed inputs')
    return dict(sources=pin, kg=model.kg, shape='short', gearKg=model.gearKg,
                pairKg=PAIR, packKg=pack.pack_mass(), boxKg=inventory()[1], upperKg=model.upperMass,
                lowerKg=model.weight/model.gravity-model.upperMass, controlMm=CONTROL, planesMm=settings,
                rows=rows, transition=None, loadedMotion=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write('\n')
