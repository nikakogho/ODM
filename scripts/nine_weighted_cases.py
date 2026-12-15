"""Replay the two short 60 kg mass distributions on the same virtual drive."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_inertia, nine_preload as previous

b, load, pack, require = previous.b, previous.load, previous.pack, previous.require
study = load.study
drive, kernel = study.r.drive, study.r.floor.kernel
CASES = ('control','revised')
METHODS = ('pitch','exact')


def sources():
    pin = previous.sources()
    require(pin == b.read(previous.OUTPUT)['sources'], 'Changed initial stance')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest() for k in
                    (previous.OUTPUT, 'scripts/nine_inertia.py', 'scripts/nine_weighted_cases.py')}}


def prepare(case):
    require(case in CASES, 'Unknown comparison')
    cfg, base, tips, match = study.transfer(60, 'short')
    pair = 7. if case == 'control' else 8.56
    m = load.with_mass(base, load.brake_position('short'), pair-7)
    if case == 'revised':
        m = pack.with_pack(m, pack.pack_position('short'), pack.pack_mass())
    initial, = [r for r in b.read(previous.OUTPUT)['rows']
                if r['pairKg']==pair and r['gearKg']==m.gearKg]
    require(initial['entry']=='flat', 'No regular starting pose')
    changed = nine_inertia.adjust(cfg, base, m)
    require(changed['drive']==cfg['drive'] and changed['geometry']==cfg['geometry'],
            'Changed drive or geometry')
    pose, _ = drive.standing(m, changed, changed['drive']['tail_tension_n'])
    require(abs(pose['ground']-initial['groundN'])<1e-8, 'Changed floor support')
    dx = load.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]
    dx -= changed['geometry']['left_eye_lower_local_m'][0]
    state = list(drive.slip.solve(m,.3,200))[-1]
    new, _, _ = drive.prior.equal.line.measure(m,state,1.,changed['cable'],dx)
    if case == 'control':
        require(new==match and changed==cfg, 'Changed control')
    return changed, m, tips, new


def inspect(ctx, cfg, m):
    a = ctx[0].i21.a5b
    body, drive_model = a.body, a.drive
    total = m.kg + m.gearKg
    lower = total - m.upperMass
    bd = cfg['body']
    def check(values, expected):
        np.testing.assert_allclose(values,expected,rtol=0,atol=1e-10)
    check([drive_model.moving_mass_kg, body.total_mass_kg, body.upper_mass_kg, body.lower_mass_kg],
          [total,total,m.upperMass,lower])
    check(body.joint_to_upper_com_local_m, (0., *m.upper))
    check(body.lower_com_to_joint_local_m, (0., *m.lower))
    check(body.upper_inertia_local_kg_m2, [m.upperMass*x*x for x in bd['upper_radius_gyration_m']])
    check(body.lower_inertia_local_kg_m2, [lower*x*x for x in bd['lower_radius_gyration_m']])
    return dict(totalKg=body.total_mass_kg, movingKg=drive_model.moving_mass_kg,
                upperKg=body.upper_mass_kg, lowerKg=body.lower_mass_kg,
                upperCentre=body.joint_to_upper_com_local_m, lowerCentre=body.lower_com_to_joint_local_m,
                upperInertia=body.upper_inertia_local_kg_m2, lowerInertia=body.lower_inertia_local_kg_m2,
                ratio=drive_model.total_ratio, capacityAh=drive_model.battery_pack_capacity_a_h)


def run(work):
    folder, case, dt, method, setup = work
    cfg, m, _, match = setup
    job = (60,'short',dt,1.9)
    make = kernel.experiment
    calls = []
    def checked(*args):
        ctx = make(*args)
        calls.append(inspect(ctx, cfg, m))
        return ctx
    with patch.object(kernel, 'experiment', checked):
        data = study.experiment(job, method, setup)
    require(calls and all(x==calls[0] for x in calls), 'No matching body')
    data.update(case=case, body=calls[0], matchM=match, scenes=len(calls))
    for run in (data['ascent'], data['trip']):
        if run:
            require(run['gearKg']==30 and abs(run.get('weightN',m.weight)-m.weight)<1e-8,
                    'Archived solver labels changed')
            # The archived output label is a literal. Use the verified equipment mass.
            run['gearKg'] = m.gearKg
    with study.f.filename(folder/case/method, job).open('x', encoding='utf8') as fp:
        json.dump(data,fp,allow_nan=False)
    end = data['trip'] or data['ascent']
    print(case, dt, method, end['end'], data.get('noEstimate') or end['stop'], flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    folder = parser.parse_args().folder
    pin = sources()
    folder.mkdir()
    jobs = []
    for case in CASES:
        setup = prepare(case)
        for method in METHODS:
            (folder/case/method).mkdir(parents=True)
            jobs.extend((folder,case,dt,method,setup) for dt in study.STEPS)
    with ProcessPoolExecutor(max_workers=8) as pool:
        list(pool.map(run,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
