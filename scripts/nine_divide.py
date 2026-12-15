"""Screen one upper and one lower brake mass with a fixed forward battery."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import subprocess
from unittest.mock import patch

import numpy as np
from scripts import nine_pelvis as p, nine_pair as pair, nine_thigh as thigh

JS = 'scripts/nine_divide.js'
OUTPUT = 'project/nine-divide.json'
ONE = 3.5
TRIALS = ((340, 0), (353.4, 0), (340, 30), (353.4, 30))


def sources():
    pin = {}
    for study in (thigh, pair):
        old = study.sources()
        p.require(old == p.read(study.OUTPUT)['sources'], 'Prior results changed')
        pin.update(old)
    for name in (thigh.OUTPUT, pair.OUTPUT, JS, 'scripts/nine_divide.py'):
        pin[name] = sha256((p.ROOT/name).read_bytes()).hexdigest()
    return pin


def split(base, old, items, height, shift, offset):
    x, _, z = items[7]['centre']
    centre = [x, height, z+shift]
    battery = items[4]
    p.require(battery['mm'] == [76.2, 152.4, 71.12] and
              battery['centre'][:2] == [0, 199.2] and
              abs(z+8.11-battery['centre'][2]) < 1e-8 and
              abs(x) == 76.5 and items[7]['mm'] == [150, 150, 54.9] and
              hypot(abs(x)-38.1, height-275.4) > 75, 'Drawing changed')
    # Keep this proxy in the upper wall check. The previous solver omits
    # everything labelled brake from that check as both used to be lower.
    kept = items[:7]+[dict(items[7], key='upperBrake', centre=centre)]
    mass = old.upperMass+ONE
    upper = tuple((a*old.upperMass+.001*b*ONE)/mass
                  for a,b in zip(old.upper, centre[1:], strict=True))
    weights = [p.g.WEIGHTS[v['key']] for v in items[:8]]
    p.require(abs(sum(weights)-15.8) < 1e-9 and abs(mass-.45*base.kg-19.49) < 1e-9
              and mass*base.gravity*hypot(*upper) < base.spring, 'Mass or spring mismatch')
    moments = np.array(weights) @ np.array([v['centre'][1:] for v in kept])
    direct = .45*base.kg*np.array(base.upper)+.001*(moments+3.69*np.array([280, offset]))
    np.testing.assert_allclose(mass*np.array(upper), direct, atol=1e-10, rtol=0)
    return replace(old, upperMass=mass, upper=upper), kept


def balance():
    info, tests = p.g.prepare()
    previous = p.read(p.OUTPUT)
    p.require(info['remainingUpperKg'] == 3.69 and info['lowerKg'] == 7.01 and
              p.PAIR == 2*ONE and previous['excludedHeavy']['beforeHarnessKg'] > 30,
              'Review equipment ledger')
    data = p.front.geometry(30)
    cases = []
    for mode, shape, base, *_ in tests:
        if mode != 'flat':
            continue
        ref, = [v for v in previous['rows'] if (v['kg'], v['shape']) == (base.kg, shape)]
        items = data[shape]['groups'][0]
        plane = info['planesMm'][shape]
        lo, hi = p.b.window(base)
        models = {}
        for name, offset in zip(p.g.SCENARIOS, (0, -plane, plane), strict=True):
            old = p.upper_model(base, items, 3.69, offset)
            ctrl = p.window(old, items, lo, hi)
            p.require(all(ref['windows'][name][k] == v for k,v in ctrl.items()),
                      'Changed two-lower control')
            models[name] = old, offset
        cases.append((base, shape, items, models, lo, hi))
    p.require(len(cases) == 9, 'Missing controls')
    original = p.path.prior.hold.reference()[:3]
    shapes = p.path.pitch.floor.shapes()
    trials, errors = [], []
    # Scope the legacy solver's moved mass to one proxy for this serial run.
    with patch.object(p, 'PAIR', ONE), p.path.h.run.replay.inputs() as dirs:
        scenes = {}
        for kg in (60, 90, 120):
            cfg = p.path.h.config(dirs['reference'], kg, .001)
            cfg = dict(cfg, equipment=dict(cfg['equipment'], lower_fraction=10.51/30))
            dyn, state, eyes, _ = p.path.h.run.inputs.adapt(*original, cfg)
            scene = replace(dyn.i22b, wall_stiffness_n_per_m=
                            dyn.i22b.wall_stiffness_n_per_m*p.path.base.PLAN['ratio'])
            scenes[kg] = scene, state, eyes, p.path.pitch.floor.frame.registration(kg)[0]
        for height, shift in TRIALS:
            rows = []
            for base, shape, items, models, lo, hi in cases:
                scene, state, eyes, rot = scenes[base.kg]
                feet = np.array(shapes[shape]['dense'])/1000
                windows = {}
                for name, (old, offset) in models.items():
                    m, kept = split(base, old, items, height, shift, offset)
                    w = p.window(m, kept, lo, hi)
                    windows[name] = w
                    for point in (w['start'], w['end']):
                        if point is None:
                            continue
                        for y in p.LEVELS:
                            errors.append(p.check(m, y, point['depthMm'][str(y)], point['angle'],
                                                  scene, state, eyes, feet, rot))
                rows.append(dict(kg=base.kg, shape=shape, windows=windows))
            trials.append(dict(heightMm=height, shiftMm=shift, summary=p.summary(rows), rows=rows))
    return dict(trials=trials, controls=len(cases)*3, upperKg=19.49, lowerKg=10.51,
                validations=len(errors), excludedHeavy=previous['excludedHeavy'],
                largest={k:max(v[k] for v in errors) for k in ('linear', 'angular')})


def clearance():
    prior = p.read(pair.OUTPUT)
    def run(channel):
        raw = subprocess.check_output(['node', JS], cwd=p.ROOT, text=True, timeout=300,
                                      input=json.dumps(channel))
        row = json.loads(raw)
        n, j = channel['grid'], channel['waistIndex']
        old, = [r for r in prior['channels'] if (r['grid'], r['waistIndex']) == (n, j)]
        p.require(row['control'] == old['edges']['upper'] and
                  row['reflectedControl'] == old['mirrored']['upper'] and
                  channel['count'] == old['triangles'], 'Geometry controls changed')
        return dict(grid=n, waistIndex=j, **row)
    channels = pair.mesh.build()
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(run, channels, timeout=360))


def report():
    pin = sources()
    result = balance()
    channels = clearance()
    p.require(len(channels) == 4 and pin == sources(), 'Missing channel or changed input')
    return dict(sources=pin, **result, channels=channels, shape='short',
                fixedExcluded=all(v['fixed']['upper'] < 75 for v in channels),
                bothExcluded=all(v['uprightBoth']['upper'] < 75 and
                                 v['sidewaysBoth']['boxes'] == 0 for v in channels),
                lowerPlacement=None, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['validations'], result['largest'], result['fixedExcluded'], result['bothExcluded'])
