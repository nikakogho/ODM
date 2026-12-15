"""Replay a single tensioned start with only the drawn heel support changed."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_weighted_cases as prior

b, require, study, drive = prior.b, prior.require, prior.study, prior.drive
floor, drawing = study.r.floor, prior.load.p.pitch.floor
SHIFTS = dict(rearward=-2.34375, original=0., forward=2.34375)
CASES = tuple(SHIFTS)
STEPS = study.STEPS


def sources():
    return {**prior.sources(), **{k: sha256((b.ROOT/k).read_bytes()).hexdigest()
                                  for k in ('scripts/nine_heel_cases.py', 'docs/nine-foot.md')}}


def filename(folder, case, dt):
    return study.f.filename(folder/case/'pitch', (60, 'short', dt, 1.9))


def edges(foot):
    ring = foot[foot[:, 1] == foot[:, 1].min()]
    return [[float(ring[0, 1])/1000, float(z)/1000] for z in (ring[:, 2].min(), ring[:, 2].max())]


def shifted(base, shapes, shift):
    require(shift in SHIFTS.values(), 'Unexpected heel shift')
    reference = shapes['short']
    other = edges(np.array(shapes['light']['dense'][0]))
    require(abs(1000*(base.sole[0][1]-other[0][1])-SHIFTS['forward']) < 1e-9,
            'Changed comparison drawing')
    sole = [list(v) for v in base.sole]
    sole[0][1] += shift/1000
    changed = dict(reference)
    for key in ('dense', 'viewer'):
        feet = np.array(reference[key])
        require(len(feet) == 2, 'Missing foot')
        for foot in feet:
            np.testing.assert_allclose(edges(foot), base.sole, rtol=0, atol=1e-12)
            # Taper the displacement from the back of the lowest ring to
            # zero at joint depth. Leave the toe and all higher rings fixed.
            rear = (foot[:, 1] == foot[:, 1].min()) & (foot[:, 2] < 0)
            foot[rear, 2] += shift * foot[rear, 2] / foot[rear, 2].min()
            np.testing.assert_allclose(edges(foot), sole, rtol=0, atol=1e-12)
        changed[key] = feet.tolist()
    return replace(base, sole=sole), changed


def prepare(case, setup, shapes):
    cfg, base, tips, match = setup
    shift = SHIFTS[case]
    m, feet = shifted(base, shapes, shift)
    pose, paid = drive.standing(base, cfg, cfg['drive']['tail_tension_n'])
    require(pose['mode'] == 'flat' and pose['lower'] == m.flat, 'Changed common start')
    # Check the old entry independently. A missing unloaded flat stance does
    # not change which tensioned state is supplied to the dynamic comparison.
    heel = prior.load.d.n.start(m)
    require(abs(heel + shift - prior.load.d.n.start(base)) < 1e-9, 'Changed start margin')
    try:
        zero = m.balance(0.)
    except ValueError as exc:
        if 'different signs' not in str(exc) or heel >= 0:
            raise
        entry = 'no flat start'
    else:
        require(zero['mode'] == 'flat' and heel > 0, 'Unexpected zero-pull stance')
        entry = 'flat'
    joint = floor.turn(m.lower, m.flat)
    world = [pose['z'] + joint[1] + pt[1] for pt in m.sole]
    location = drive.slip.location(m, pose)
    require(abs(location-world[0]) < 1e-12 and abs(location-pose['s']-shift/1000) < 1e-12,
            'Body translated with heel')
    loaded = pose['contact'] + pose['z'] - location
    width = world[1]-world[0]
    require(0 < loaded < width, 'Outside support interval')
    audit = dict(entry=entry, heelMm=heel, loadedHeelMm=1000*loaded, soleM=world, paidM=paid,
                 pose=[pose[k] for k in ('y','z','lower','upper')], contactM=pose['z']+pose['contact'],
                 groundN=pose['ground'], horizontalN=pose['horizontal'], pullN=cfg['drive']['tail_tension_n'])
    return (cfg, m, tips, match), feet, dict(pose, s=location), audit


def verify_start(audit, q, v, paid, speed, out, values):
    require(q.tolist() == audit['pose'] and not np.any(v) and paid == audit['paidM'] and speed == 0,
            'Changed initial pose or command')
    heel, toe = audit['soleM']
    cop = (values['rear']*heel + values['front']*toe)/values['floor']
    require(min(values['rear'], values['front']) > 0 and values['mode'] == 'stick'
            and abs(cop-audit['contactM']) < 1e-8 and abs(values['gap']) < 1e-9
            and abs(values['floor']-audit['groundN']) < 1e-5
            and abs(values['friction']-audit['horizontalN']) < 1e-5
            and abs(values['pull']-audit['pullN']) < 1e-5 and max(abs(out)) < 1e-8,
            'Tensioned equilibrium changed')
    return dict(rearN=values['rear'], frontN=values['front'], gapM=values['gap'],
                maxInitialRate=float(max(abs(out))), forceError=values['forceError'])


def run(work):
    folder, case, dt, prepared = work
    setup, feet, pose, audit = prepared
    cfg, m, _, match = setup
    make, advance = prior.kernel.experiment, floor.advance
    scenes, initial, events = [], [], []
    tick = 0
    def checked(*args):
        nonlocal tick
        ctx = make(*args)
        require(args[-1] is feet, 'Different foot mesh')
        scenes.append(prior.inspect(ctx, cfg, m))
        tick = 0
        return ctx
    def standing(model, config, tail):
        require(model == m and config == cfg and tail == audit['pullN'], 'Different start')
        return dict(pose), audit['paidM']
    def observed(ctx, model, q, v, paid, speed, step, mu):
        nonlocal tick
        out, values = advance(ctx, model, q, v, paid, speed, step, mu)
        if tick == 0:
            require(step == dt and model == m, 'Changed model')
            initial.append(verify_start(audit, q, v, paid, speed, out, values))
        # Keep contact timing even if the estimator later rejects the return.
        if len(scenes) == 2 and (not events or events[-1]['mode'] != values['mode']):
            events.append(dict(s=tick*dt, mode=values['mode'], loadN=values['floor'],
                               frontN=values['front'], rearN=values['rear']))
        tick += 1
        return out, values
    with patch.object(drawing, 'shapes', lambda: {'short': feet}), \
         patch.object(drive, 'standing', standing), patch.object(prior.kernel, 'experiment', checked), \
         patch.object(floor, 'advance', observed):
        data = study.experiment((60,'short',dt,1.9), 'pitch', setup)
    require(1 <= len(scenes) == len(initial) <= 2 and scenes[0] == scenes[-1]
            and initial[0] == initial[-1], 'Different repeated start')
    data.update(case=case, shiftMm=SHIFTS[case], initial=dict(audit, **initial[0]),
                returnEvents=events, body=scenes[0], matchM=match, scenes=len(scenes))
    for run_data in (data['ascent'], data['trip']):
        if run_data:
            require(run_data['gearKg'] == 30 and abs(run_data.get('weightN',m.weight)-m.weight) < 1e-8,
                    'Archived solver labels changed')
            run_data['gearKg'] = m.gearKg
    with filename(folder, case, dt).open('x', encoding='utf8') as stream:
        json.dump(data, stream, allow_nan=False)
    end = data['trip'] or data['ascent']
    print(case, dt, end['end'], data.get('noEstimate') or end['stop'], flush=True)


def jobs(folder):
    setup = prior.prepare('revised')
    shapes = drawing.shapes()
    return [(folder, case, dt, prepared) for case in CASES
            for prepared in [prepare(case, setup, shapes)] for dt in STEPS]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, required=True)
    folder = parser.parse_args().folder
    pin = sources()
    work = jobs(folder)
    folder.mkdir()
    for case in CASES:
        (folder/case/'pitch').mkdir(parents=True)
    with ProcessPoolExecutor(max_workers=6) as pool:
        list(pool.map(run, work, timeout=600))
    require(pin == sources(), 'Changed inputs')
    (folder/'identity.json').write_text(json.dumps(pin), encoding='utf8')
