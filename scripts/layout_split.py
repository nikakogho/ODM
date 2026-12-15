"""Reconcile carried mass, then vary its allocation in the two-segment static model."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import brake_options as options
from scripts import posture_path as path
from scripts import slip_path as friction

ROOT, require = path.ROOT, path.require
OUTPUT = 'project/layout-split.json'


def ledger(data):
    base, extra = data['harness-room'], data['brake-options']
    require(extra == options.report(), 'Reconcile the previous estimates')
    inventory = data['line-inventory']['inventory']
    split = data['light-gear']['allocation']
    gear = base['carriedKg']
    below = round(gear['line'] + split['rollersKg'], 8)
    above = round(gear['drivePair'] + gear['power'] + gear['electronics']
                  + gear['limiterPair'] + split['frameKg'], 8)
    total, lower = base['trialKg'], inventory['allBelowKg']
    upper = total - lower
    require((above, below) == (base['upperKg'], base['lowerKg'])
            and round(below + split['harnessKg'], 8) == lower
            and total == 30 and gear['line'] == 4.1, 'Check support and line allocation')
    worn = data['technic-inputs']['sizes']['M/L']['grams'] / 1000
    spec = data['joint-inputs']
    pack_floor = spec['pack']['overLb'] * .45359237
    tolerance = 2 * spec['actuator']['toleranceG'] / 1000
    require(round(gear['power'] - pack_floor + tolerance, 8)
            == round(data['joint-cost']['allowanceCaseKg'] - data['joint-cost']['partialOverKg'], 8),
            'Power and drive changes must be separate')
    cases = []
    for ex in base['examples'] + extra['examples']:
        if ex['role'] != 'service':
            continue
        for source, weight in ex['weights'].items():
            room = round(upper - above - weight['pairKg'], 8)
            require(room == weight['upperRoomKg'] and round(lower - below, 8) == weight['lowerRoomKg'],
                    'Reconcile previous split')
            # The listing gives a strict lower bound on pack mass. Corresponding
            # room is strictly LESS than the limits in the last three fields.
            limit = round(room + gear['power'] - pack_floor, 8)
            cases.append(dict(name=ex['name'], source=source, pairKg=weight['pairKg'],
                              upperRoomKg=room, customRoomKg=weight['roomKg'],
                              wornRoomKg=round(weight['roomKg'] - worn, 8),
                              upperPackOnlyUnderKg=limit, upperLightDrivesUnderKg=round(limit+tolerance, 8),
                              wornLightDrivesUnderKg=round(limit+tolerance+lower-below-worn, 8)))
    ref = cases[0]
    require((ref['name'], ref['source']) == ('BFK458-12N', 'catalogue'), 'Changed reference')
    # Allocate all the unassigned weight to one segment at a time. Preserve 30 kg.
    layouts = dict(upper=below, worn=round(below+worn, 8), prior=lower,
                   lower=round(below+worn+ref['wornRoomKg'], 8))
    return dict(totalKg=total, oldHarnessKg=split['harnessKg'], wornKg=worn, customKg=None,
                lineKg=gear['line'], rollersKg=split['rollersKg'], frameKg=split['frameKg'],
                upperBaseKg=above, lowerBaseKg=below, packOverKg=pack_floor,
                powerKg=gear['power'], pairToleranceKg=tolerance, cases=cases,
                lowerRoomKg=round(lower-below-worn, 8), layouts=layouts, installedKg=None)


def compare(ref, layout, kg_below, cfg, original, shapes):
    kg, profile = ref['kg'], ref['profile']
    model = path.pitch.Model(**ref['model'])
    old = cfg['equipment']
    require(old == dict(mass_kg=30., lower_fraction=7.01/30) and
            abs(model.upperMass - (kg*.45+22.99)) < 1e-9, 'Changed reference split')
    changed = dict(cfg, equipment=dict(old, lower_fraction=kg_below/30))
    dyn, state, eyes, _ = path.h.run.inputs.adapt(*original, changed)
    scene = replace(dyn.i22b, wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
    body = scene.i21.a5b.body
    require(abs(body.lower_mass_kg - kg*.55 - kg_below) < 1e-9
            and abs(body.total_mass_kg - kg - 30) < 1e-9, 'Changed wearer mass')
    if layout != 'prior':
        model = replace(model, upperMass=body.upper_mass_kg)
    R = path.pitch.floor.frame.registration(kg)[0]
    feet = np.array(shapes[profile]['dense'])/1000
    states = [model.balance(i/path.STEPS) for i in range(path.STEPS+1)]
    rows = [path.record(model, q, i) for i, q in enumerate(states)]
    summary = path.summarize(rows)
    if layout == 'prior':
        require(summary == ref['summary'] and all(rows[s['i']] == s for s in ref['samples']),
                'Static control differs')
    # Check the actual kernel at the ends, first changes and additional near-unloaded sample.
    checks = []
    for i in sorted({0, summary['firstBoth'], summary['firstEdge'], path.STEPS-1, path.STEPS}):
        checks.append(path.validate(scene, state, eyes, feet, R, states[i], i/path.STEPS))
    late = model.balance(.999)
    checks.append(path.validate(scene, state, eyes, feet, R, late, .999))
    require(path.STEPS == 200 and states[-2]['ground'] > late['ground'] > 0, 'Changed probe')
    loads = states[-1]['rows']
    grip = []
    if kg == 120 and profile == 'short' and layout in ('prior', 'lower'):
        for n in (1000, 2000):
            sequence = list(friction.slip.solve(model, .3, n))
            stats = friction.summary(model, sequence)
            if layout == 'prior' and n == 1000:
                old_case, = [r for r in path.read(friction.OUTPUT)['cases']
                             if (r['kg'], r['profile'], r['mu']) == (kg, profile, .3)]
                require(stats == old_case['fine'], 'Changed friction control')
            probes = []
            for level in (995, 998, 999):
                q = sequence[n*level//1000]
                checks.append(path.validate(scene, state, eyes, feet, R, q, level/1000, q['horizontal']))
                probes.append(dict(perThousand=level, edge=q['mode'], floorN=round(q['ground'], 6),
                                   tiltDeg=round(path.degrees(q['lower']-model.flat), 7)))
            grip.append(dict(mu=.3, steps=n, netMm=round(stats['netMm'], 6), probes=probes))
    return dict(kg=kg, profile=profile, layout=layout, lowerGearKg=kg_below, friction=grip,
                upperGearKg=round(30-kg_below, 8), firstEdge=summary['firstEdge'],
                edge995=states[-2]['mode'], edge999=late['mode'],
                floor995N=round(states[-2]['ground'], 6), floor999N=round(late['ground'], 6),
                endWeakPct=round(100*min(loads)/sum(loads), 5),
                endUpperDeg=round(rows[-1]['upperDeg'], 5), kernelChecks=len(checks))


def report():
    names = ['harness-room', 'brake-options', 'line-inventory', 'light-gear', 'technic-inputs',
             'joint-inputs', 'joint-cost', 'lower-hold', 'posture-path', 'stance-return']
    files = ['project/'+name+'.json' for name in names]
    data = {k: path.read(p) for k, p in zip(names, files, strict=True)}
    files += ['scripts/layout_split.py', 'scripts/pitch_balance.py', 'scripts/posture_path.py',
              'scripts/lower_hold.py', 'scripts/continuous_climb.py', 'scripts/foot_response.py']
    files += ['scripts/slip_path.py', 'scripts/sole_slip.py', friction.OUTPUT]
    hashes = {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in files}
    for k in files[7:9] + files[11:]:
        require(hashes[k] == data['stance-return']['sources'][k], 'Return sources changed')
    result = ledger(data)
    profiles = path.pitch.floor.shapes()
    original = path.prior.hold.reference()[:3]
    trials = []
    with path.h.run.replay.inputs() as dirs:
        for kg in (60, 90, 120):
            cfg = path.h.config(dirs['reference'], kg, .001)
            old = [r for r in data['lower-hold']['rows'] if r['kg'] == kg]
            require(len(old) == 3 and all(abs(r['lowerMassKg'] - kg*.55 - 7.01) < 1e-9
                    and abs(r['upperMassKg'] - kg*.45 - 22.99) < 1e-9 for r in old), 'Hold changed')
            for ref in data['posture-path']['cases']:
                if ref['kg'] == kg:
                    for label, below in result['layouts'].items():
                        trials.append(compare(ref, label, below, cfg, original, profiles))
    return dict(sources=hashes, ledger=result, trials=trials, dynamicVerified=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(result, fp, indent=2, allow_nan=False)
        fp.write('\n')
