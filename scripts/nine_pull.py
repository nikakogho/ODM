"""Change only the lower-local pull depth in the virtual rear-layout model."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scripts import nine_balance as b

p, require = b.path, b.require
OUTPUT = 'project/nine-pull.json'
SHIFT = 80.
NAMES = ('centred', 'rear', 'forward')


def sources():
    pin = b.sources()
    require(pin == b.read(b.OUTPUT)['sources'], 'Check earlier balance inputs')
    return {**pin, **{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                      for k in (b.OUTPUT, 'scripts/nine_pull.py')}}


def moved(base, shift):
    return replace(base, eye=(base.eye[0], base.eye[1]-.001*shift))


def limits(m):
    # A wider angle bracket is needed as the horizontal component increases.
    def margin(a):
        return b.share(b.reference(m, a))-b.MIN_SHARE
    require(margin(m.flat) > 0, 'Lost contact near flat')
    return [brentq(margin, *sorted((m.flat, m.flat+s*.09)), xtol=1e-14) for s in (-1, 1)]


def residuals(model, shift):
    m = moved(model, shift)
    return [m.solve(a, 1., b.edge(a, m))['pitch'] for a in limits(m)]


def interval(model, control):
    samples = [residuals(model, d) for d in range(0, 181, 10)]
    np.testing.assert_allclose(samples[0], control['pitchNm'], rtol=0, atol=1e-8)
    require(not control['bracketed'] and max(samples[0]) < 0 and
            np.all(np.diff(samples, axis=0) > 0), 'Changed control or slope')
    roots = [brentq(lambda x:residuals(model, x)[k], 0, 180, xtol=1e-10) for k in (0, 1)]
    require(roots[0] < SHIFT < roots[1], 'Check common test offset')
    return roots


def endpoint(m, shift):
    trial = moved(m, shift)
    lo, hi = limits(trial)
    angles = sorted(set(np.linspace(lo, hi, 129).tolist()+[trial.flat]))
    def solve(a):
        return trial.solve(a, 1., b.edge(a, trial))
    values = [solve(a)['pitch'] for a in angles]
    require(np.all(np.diff(values) < 0), 'Revisit angle sweep')
    if abs(values[0]) < 1e-7:
        a = lo
    elif abs(values[-1]) < 1e-7:
        a = hi
    else:
        a = brentq(lambda a:solve(a)['pitch'], lo, hi, xtol=1e-14)
    q = solve(a)
    require(abs(q['pitch']) < 1e-7 and b.share(q) >= b.MIN_SHARE-1e-9, 'Lost wall support')
    return q


def start(m):
    # At zero line force the pitch margin is independent of the line origin.
    back, front = [m.solve(m.flat, 0., i) for i in (0, 1)]
    require(front['pitch'] < 0 and abs(back['required']-front['required']) < 1e-9,
            'Revisit active foot edge')
    return 1000*(back['required']-back['contact'])


def analyse(base, info, shape, key, prior, scene, state, eyes, feet, R):
    height, rear = b.geometry(base, info, shape, key)
    require(prior['boxRearMm'] == rear, 'Changed layout')
    def layout(offset):
        return b.placed(base, height, rear+offset*info['remainingUpperKg']/info['boxKg'], info['boxKg'])
    plane = info['planesMm'][shape]
    # Report a limiting offset only inside the tested sensitivity band.
    threshold = (brentq(lambda x:start(layout(x)), -plane, plane)
                 if start(layout(plane)) <= 0 else None)
    scenarios = {}
    for name, offset in zip(NAMES, (0, plane, -plane), strict=True):
        m = layout(offset)
        bounds = interval(m, prior['scenarios'][name])
        checks = []
        kernel = b.kernel(scene, m)
        def verify(q, f, shift):
            translated = tuple((x, y, z-.001*shift) for x,y,z in eyes)
            checks.append(p.validate(kernel, state, translated, feet, R, q, f))
        for d in bounds:
            q = endpoint(m, d)
            require(abs(b.share(q)-b.MIN_SHARE) < 1e-8, 'Boundary drift')
            verify(q, 1., d)
        trial = moved(m, SHIFT)
        q = endpoint(m, SHIFT)
        verify(q, 1., SHIFT)
        margin = start(trial)
        require(abs(start(m)-margin) < 1e-9 and (margin > 0) == (threshold is None or offset < threshold),
                'Unloaded comparison changed')
        trace = None
        if margin > 0:
            records = []
            for i in range(p.STEPS+1):
                f = i/p.STEPS
                state_i = trial.balance(f, span=.08)
                verify(state_i, f, SHIFT)
                records.append(p.record(trial, state_i, i))
            require(abs(q['lower']-state_i['lower']) < 1e-8, 'Missed endpoint')
            trace = p.summarize(records)
        peaks = np.max(checks, axis=0)
        scenarios[name] = dict(shiftMm=bounds, wallShare=b.share(q), normalN=q['normal'],
                               heelMm=margin, path=trace, checks=len(checks),
                               linear=float(peaks[0]), angular=float(peaks[1]))
    return dict(kg=base.kg, shape=shape, layout=key, otherRearLimitMm=threshold, scenarios=scenarios)


def summarize(rows):
    out = {}
    for key in ('flat', 'stack'):
        trials = [r for r in rows if r['layout'] == key]
        require(len(trials) == 9, 'Case count changed')
        out[key] = {}
        for name in NAMES:
            cases = [r['scenarios'][name] for r in trials]
            out[key][name] = dict(commonMm=[max(c['shiftMm'][0] for c in cases),
                                           min(c['shiftMm'][1] for c in cases)],
                                  paths=sum(c['path'] is not None for c in cases),
                                  minHeelMm=min(c['heelMm'] for c in cases),
                                  minShare=min(c['wallShare'] for c in cases))
    return out


def report():
    pin = sources()
    info = b.inventory()
    old = b.read(b.OUTPUT)
    require(info == old['inventory'] and p.STEPS == 200, 'Changed comparison')
    shapes = p.pitch.floor.shapes()
    original = p.prior.hold.reference()[:3]
    rows = []
    with p.h.run.replay.inputs() as dirs:
        for kg in (60, 90, 120):
            cfg = p.h.config(dirs['reference'], kg, .001)
            dyn, state, eyes, _ = p.h.run.inputs.adapt(*original, cfg)
            scene = replace(dyn.i22b, wall_stiffness_n_per_m=
                            dyn.i22b.wall_stiffness_n_per_m*p.base.PLAN['ratio'])
            R = p.pitch.floor.frame.registration(kg)[0]
            for ref in b.read(p.OUTPUT)['cases']:
                if ref['kg'] != kg:
                    continue
                shape = ref['profile']
                base = p.pitch.Model(**ref['model'])
                saved, = [r for r in old['cases'] if (r['kg'], r['profile']) == (kg, shape)]
                feet = np.array(shapes[shape]['dense'])/1000
                for key, prior in saved['layouts'].items():
                    rows.append(analyse(base, info, shape, key, prior, scene, state, eyes, feet, R))
    require(pin == sources(), 'Changed inputs')
    cases = [c for r in rows for c in r['scenarios'].values()]
    return dict(sources=pin, shiftMm=SHIFT, summary=summarize(rows), rows=rows,
                checks=sum(c['checks'] for c in cases), controls=len(cases),
                largest={k:max(c[k] for c in cases) for k in ('linear', 'angular')},
                excludedHeavyKg=info['excludedBeforeHarnessKg'], frameClearance=None,
                loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['summary'], result['checks'], result['largest'])
