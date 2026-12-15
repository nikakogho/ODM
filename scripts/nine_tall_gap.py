"""Reconstruct each tall lower frame and bound its distance to the revised pack."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_row_gap as gap, nine_tall as tall, nine_tall_cases as cases

read, ROOT, require = gap.read, gap.ROOT, gap.require
frame = gap.static.frame
study = frame.depth.load.study
OUTPUT = 'project/nine-tall-gap.json'
PLANE, ORDER, STEP = 160, 'LBD', 10
WEIGHTS = (60, 120)


def sources():
    pins = cases.sources()
    for name, value in gap.sources().items():
        require(pins.setdefault(name, value) == value, 'Conflicting source '+name)
    for name in (tall.OUTPUT, 'scripts/nine_tall_gap.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    require(read(tall.OUTPUT)['sources'] == tall.sources(), 'Changed static setup')
    return pins


def rebuild(kg):
    # The original arm clearance survey included 16 rigid segments for this
    # weight and shape. Recover their actual coordinates before changing boxes.
    route = study.cases.spans
    original = route.geometry
    records = []

    def capture(case, *args):
        path, info = original(case, *args)
        segments = path['trial']['segments']
        fixed = np.array([v for j in range(2) for v in (
            *segments[5*j:5*j+3], *path['low'][3*j:3*j+3], *path['high'][2*j:2*j+2])])
        require((case[0], case[1].kg, case[4]) == ('tall', kg, PLANE) and
                frame.d.centroid(fixed, case[3])[0] == info['lengthMm'], 'Changed tall frame')
        records.append((fixed, case[3], case[5]))
        return path, info

    with patch.object(route, 'geometry', capture):
        _, base, _, _ = study.transfer(kg, 'tall')
    (fixed, rotation, boxes), = records
    lower = fixed @ rotation.T
    old = gap.layout(lower, 'LDB', 0, PLANE)
    require(len(boxes) == 9 and fixed.shape == (16, 2, 3), 'Missing geometry')
    for i, (j, centre, size) in enumerate(boxes):
        require(i == j and np.array_equal(old[2][i], size), 'Changed control box')
        np.testing.assert_allclose(old[1][i], centre, atol=1e-9, rtol=0)
    source, = [r for r in read(frame.levels.OUTPUT)['rows'] if (r['kg'], r['shape']) == (kg, 'tall')]
    errors = []
    for ref in source['checks']:
        pose = base.balance(ref['level']/100, span=.08)
        actual = gap.closest(old, pose['lower']-pose['upper'])
        errors.append(abs(actual['minBoxMm']-ref['minBoxMm']))
        require(actual['withinRadius'] == ref['withinRadius'], 'Changed control envelope')
    require(len(errors) == 5 and max(errors) < 1e-8, 'Incorrect route registration')
    return fixed, rotation, dict(kg=kg, staticEndpoints=len(errors), maxDifferenceMm=max(errors))


def controls(kg):
    fixed, rotation, checks = rebuild(kg)
    cfg, model, _, _ = tall.prepare(kg, 'revised')
    pose, _ = frame.depth.drive.standing(model, cfg, cfg['drive']['tail_tension_n'])
    parts = gap.layout(fixed @ rotation.T, ORDER, STEP, PLANE)
    # The two-angle checker applies the plane offset internally. Supply its
    # boxes at its own reference depth to avoid subtracting 5 mm twice.
    control = gap.layout(parts[0], ORDER, STEP, frame.depth.CONTROL)
    boxes = [(i, c, s) for i, (c, s) in enumerate(zip(control[1], control[2], strict=True))]
    angles = pose['lower'], pose['upper']
    check = frame.clearance((fixed, rotation, boxes), PLANE, angles)
    pitch = angles[0]-angles[1]
    start = gap.closest(parts, pitch)
    require(check['withinRadius'] == start['withinRadius'] and
            abs(check['minBoxMm']-start['minBoxMm']) < 1e-8, 'Wrong start transform')
    return parts, dict(pitch=pitch, start=start['minBoxMm']), checks


def analyze(folder, ref, parts, start, dt):
    kg = ref['kg']
    path = cases.filename(folder/str(kg), 'revised', dt)
    data = path.read_bytes()
    raw = json.loads(data)
    require((raw['case'], raw['dt'], raw['order'], raw['stepMm'], raw['planeMm']) ==
            ('revised', dt, ORDER, STEP, PLANE), 'Wrong layout or timestep')
    body, result = raw['body'], raw['result']
    require(result['job'] == [kg, 'tall', dt, 1.9] and result['gearKg'] == ref['gearKg'] and
            abs(body['totalKg']-kg-ref['gearKg']) < 1e-9 and body['movingKg'] == body['totalKg'],
            'Incorrect tall model')
    np.testing.assert_allclose(body['upperCentre'], [0., *ref['upper']], atol=1e-10, rtol=0)
    np.testing.assert_allclose(body['upperInertia'], ref['upperInertia'], atol=1e-10, rtol=0)
    coverage = gap.coverage(raw)
    angles = raw['rotationRad']
    require(abs(angles[0]-start['pitch']) < 1e-8, 'Wrong initial angle')
    first = gap.closest(parts, angles[0])
    require(abs(first['minBoxMm']-start['start']) < 1e-6, 'Wrong initial gap')
    return dict(kg=kg, case='revised', dt=dt, order=ORDER, stepMm=STEP, planeMm=PLANE,
                rawHash=sha256(data).hexdigest(), **coverage, startMm=first['minBoxMm'],
                **gap.bound(parts, angles, dt))


def report(folder):
    pins = sources()
    require(json.loads((folder/'identity.json').read_bytes()) == cases.sources(), 'Changed inputs')
    rows, checks, missed = [], [], []
    static = read(tall.OUTPUT)
    gear, = {r['gearKg'] for r in static['rows']}
    for kg in WEIGHTS:
        ref, = [r for r in static['rows'] if (r['case'], r['kg']) == ('revised', kg)]
        if ref['stop']:
            missed.append(dict(kg=kg, stop=ref['stop']))
            continue
        parts, start, check = controls(kg)
        checks.append(check)
        rows.extend(analyze(folder, ref, parts, start, dt) for dt in cases.STEPS)
    require(len(rows)+2*len(missed) == 4 and pins == sources(), 'Changed or incomplete replay')
    return dict(sources=pins, shape='tall', gearKg=gear, controls=checks,
                frameSegments=16, boxes=9, radiusMm=frame.levels.LIMIT, toleranceMm=gap.TOL,
                rows=rows, failedStarts=missed,
                scope='Radius measured from rigid segment centrelines. Bounds cover the '
                'range between the recorded pitch extremes for each run. Stops truncate the '
                'range. The five controls per weight use the original frame and pack.',
                bodyClearance=None, flexibility=None, pricedDrive=None, physicalFit=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
