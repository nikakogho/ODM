"""Bound fixed frame-to-box distances over recorded 120 kg short-model pitch ranges."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_row_gap as gap, nine_row_heavy as heavy, nine_row_heavy_cases as cases

read, ROOT, require = heavy.read, heavy.ROOT, heavy.require
frame = gap.static.frame
OUTPUT = 'project/nine-row-heavy-gap.json'


def sources():
    pins = cases.sources()
    for name, digest in gap.sources().items():
        require(pins.setdefault(name, digest) == digest, 'Conflicting source '+name)
    for name in (heavy.OUTPUT, 'scripts/nine_row_heavy_gap.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    require(read(heavy.OUTPUT)['sources'] == heavy.sources(), 'Changed static model')
    return pins


def controls():
    # Capture the actual 120 kg route. The short 60 kg frame uses a different
    # geometry despite the common stature, equipment plane and case names.
    route = heavy.study.cases.spans
    original = route.geometry
    records = []

    def capture(case, *args):
        path, info = original(case, *args)
        segments = path['trial']['segments']
        fixed = np.array([v for j in range(2) for v in (
            *segments[5*j:5*j+3], *path['low'][3*j:3*j+3], *path['high'][2*j:2*j+2])])
        require((case[0], case[1].kg, case[4]) == ('short', 120, 155) and
                frame.d.centroid(fixed, case[3])[0] == info['lengthMm'], 'Changed 120 kg frame')
        records.append((fixed, case[3], case[5]))
        return path, info

    with patch.object(route, 'geometry', capture):
        _, base, _, _ = heavy.study.transfer(120, 'short')
    (fixed, rotation, boxes), = records
    lower_frame = fixed @ rotation.T
    original_parts = gap.layout(lower_frame, 'LDB', 0, 155)
    require(len(boxes) == 9, 'Missing control box')
    for i, (j, centre, size) in enumerate(boxes):
        require(i == j and np.array_equal(original_parts[2][i], size), 'Changed control box')
        np.testing.assert_allclose(original_parts[1][i], centre, atol=1e-9, rtol=0)
    source, = [v for v in read(frame.levels.OUTPUT)['rows'] if (v['kg'], v['shape']) == (120, 'short')]
    errors = []
    for ref in source['checks']:
        pose = base.balance(ref['level']/100, span=.08)
        actual = gap.closest(original_parts, pose['lower']-pose['upper'])
        errors.append(abs(actual['minBoxMm']-ref['minBoxMm']))
        require(actual['withinRadius'] == ref['withinRadius'], 'Changed control envelope')
    require(len(errors) == 5 and max(errors) < 1e-8, 'Incorrect route registration')

    starts = {}
    for case, (order, step) in cases.CASES.items():
        cfg, model, _ = heavy.model(case)
        pose, _ = heavy.drive.standing(model, cfg, cfg['drive']['tail_tension_n'])
        parts = gap.layout(lower_frame, order, step, heavy.PLANE)
        items = [(i, c, s) for i, (c, s) in enumerate(zip(parts[1], parts[2], strict=True))]
        pitch = pose['lower']-pose['upper']
        # Cross-check the lower-relative transform against the two-angle path.
        start = frame.clearance((fixed, rotation, items), 155, (pose['lower'], pose['upper']))
        check = gap.closest(parts, pitch)
        require(start['withinRadius'] == check['withinRadius'] and
                abs(start['minBoxMm']-check['minBoxMm']) < 1e-8, 'Wrong layout transform')
        starts[case] = dict(pitch=pitch, start=check['minBoxMm'])
    return lower_frame, starts, dict(staticEndpoints=len(errors), maxDifferenceMm=max(errors))


def analyze(folder, lower_frame, starts, case, dt):
    data = cases.filename(folder, case, dt).read_bytes()
    raw = json.loads(data)
    order, step = cases.CASES[case]
    ref, = [r for r in read(heavy.OUTPUT)['rows'] if r['case'] == case]
    require((raw['case'], raw['dt'], raw['order'], raw['stepMm'], raw['planeMm']) ==
            (case, dt, order, step, 155), 'Wrong layout or time step')
    body, result = raw['body'], raw['result']
    require(result['job'] == [120, 'short', dt, 1.9] and result['gearKg'] == ref['gearKg'] and
            abs(body['totalKg']-120-ref['gearKg']) < 1e-9 and body['movingKg'] == body['totalKg'],
            'Incorrect heavy model')
    np.testing.assert_allclose(body['upperCentre'], [0., *ref['upper']], atol=1e-10, rtol=0)
    np.testing.assert_allclose(body['upperInertia'], ref['upperInertia'], atol=1e-10, rtol=0)
    coverage = gap.coverage(raw)
    angles = raw['rotationRad']
    parts = gap.layout(lower_frame, order, step, 155)
    require(abs(angles[0]-starts[case]['pitch']) < 1e-8, 'Wrong initial angle')
    first = gap.closest(parts, angles[0])
    require(abs(first['minBoxMm']-starts[case]['start']) < 1e-6, 'Wrong initial gap')
    return dict(case=case, dt=dt, order=order, stepMm=step, planeMm=155,
                rawHash=sha256(data).hexdigest(), **coverage, startMm=first['minBoxMm'],
                **gap.bound(parts, angles, dt))


def report(folder):
    pins = sources()
    require(json.loads((folder/'identity.json').read_bytes()) == cases.sources(),
            'Replay inputs changed')
    lower_frame, starts, checks = controls()
    rows = [analyze(folder, lower_frame, starts, key, dt) for key in cases.CASES for dt in cases.STEPS]
    require(len(rows) == 4 and pins == sources(), 'Changed or incomplete replay')
    return dict(sources=pins, kg=120, shape='short', gearKg=read(heavy.OUTPUT)['rows'][0]['gearKg'],
                frameSegments=16, boxes=9, radiusMm=frame.levels.LIMIT, toleranceMm=gap.TOL,
                **checks, rows=rows,
                scope='Fixed segment centrelines to rigid boxes across each observed pitch range. '
                      'The minimum is bounded over angles between the extrema of successful solver '
                      'ticks. The witness is a recorded tick. Stops truncate the range. '
                      'The five controls use the archived original frame model.',
                bodyClearance=None, flexibility=None, pricedDrive=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(args.folder), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
