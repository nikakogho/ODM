"""Replace only the upper power allowance with the manufacturer's nominal pack mass."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from math import hypot
from pathlib import Path

from scripts import nine_load as load, nine_load_check as verify

b, require = load.b, load.require
INPUT = 'project/nine-pack-inputs.json'
OUTPUT = 'project/nine-pack.json'
ALLOWANCE = 2.5


def sources():
    pin = load.sources()
    require(pin == b.read(load.OUTPUT)['sources'], 'Changed static comparison')
    return {**pin, **{k: sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (load.OUTPUT, INPUT, 'scripts/nine_pack.py')}}


def pack_mass():
    spec = b.read(INPUT)
    require(spec['featureLb'] > spec['weightOverLb'] and spec['kgPerLb'] == .45359237
            and spec['installedKg'] is None and spec['measuredNetKg'] is None,
            'Recheck nominal mass basis')
    require(b.read('project/harness-room.json')['carriedKg']['power'] == ALLOWANCE,
            'Changed pack allowance')
    return spec['featureLb'] * spec['kgPerLb']


def pack_position(shape):
    items = b.read('project/nine-boxes.json')['layouts']['flat']['items']
    (x, y, z), = [item['centre'] for item in items if item['key'] == 'power']
    require(x == 0, 'Asymmetric pack')
    return y/1000, (z-b.inventory()['planesMm'][shape])/1000


def with_pack(model, position, kg):
    # Both the removed allowance and the replacement share the same virtual box.
    delta = kg - ALLOWANCE
    upper = model.upperMass + delta
    require(kg > 0 and upper > 0, 'Invalid pack or upper mass')
    centre = tuple((model.upperMass*x + delta*y)/upper
                   for x, y in zip(model.upper, position, strict=True))
    require(upper*model.gravity*hypot(*centre) < model.spring, 'Recheck torso uniqueness')
    return replace(model, gearKg=model.gearKg + delta, upperMass=upper, upper=centre)


def solve_case(work):
    job, controls, pack = work
    original, kg, shape, pairs, _ = job
    if original is True:
        original = load.reference()
    cfg, base, tips, _ = load.study.transfer(kg, shape)
    position = load.brake_position(shape)
    power = pack_position(shape)
    lower = kg + 30 - base.upperMass
    rows = []
    for pair, control in zip(pairs, controls, strict=True):
        prior = load.with_mass(base, position, pair-pairs[0])
        require(control['position'] == list(position) and control['upper'] == list(prior.upper)
                and control['gearKg'] == prior.gearKg and control['upperKg'] == prior.upperMass
                and control['lowerKg'] == lower
                and abs(load.d.n.start(prior)-control['heelMm']) < 1e-9,
                'Changed pre-replacement geometry')
        model = with_pack(prior, power, pack)
        require(abs(kg+model.gearKg-model.upperMass-lower) < 1e-9, 'Changed lower mass')
        check = verify.make_checker(original, cfg, model, tips, shape)
        trial = load.sweep(base, model, check)
        rows.append(dict(trial, kg=kg, shape=shape, gearKg=model.gearKg, pairKg=pair,
                         position=position, packPosition=power, packKg=pack,
                         upper=model.upper, upperKg=model.upperMass, lowerKg=lower))
    return rows


def report():
    pin = sources()
    pack = pack_mass()
    jobs = load.jobs(True)
    archive = b.read(load.OUTPUT)
    controls = {(r['kg'], r['shape'], r['pairKg']): r for r in archive['rows']}
    require(len(controls) == len(archive['rows']) == 27 and archive['steps'] == load.p.STEPS,
            'Incomplete prior controls')
    work = [(job, [controls[job[1], job[2], pair] for pair in job[3]], pack) for job in jobs]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = [r for batch in pool.map(solve_case, work, timeout=480) for r in batch]
    require(pin == sources() and len(rows) == 27, 'Incomplete pack comparison')
    return dict(sources=pin, rows=rows, steps=load.p.STEPS, checks=sum(r['checked'] for r in rows),
                loadedMotion=None, physicalFit=None, installedMass=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(data, fp, indent=2, allow_nan=False)
        fp.write('\n')
