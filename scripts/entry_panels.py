"""Replay the recorded floor transfer on the same synthetic upper-panel drawings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import ascent_panels as lift
from scripts import posture_path as path
from scripts import split_motion as motion

ROOT, read, require = lift.ROOT, lift.read, lift.require
OUTPUT = 'project/entry-panels.json'
METRICS = ('standingChoice', 'family', 'local')
WINDOWS = ('startPair', 'moving', 'combined', 'everyOther')


def sources():
    old = read(lift.OUTPUT)
    require(old['sources'] == lift.sources(), 'Check earlier drawings')
    current = read(motion.OUTPUT)
    require(current['sources'] == motion.sources(), 'Check transfer inputs')
    return {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in
            (lift.OUTPUT, motion.OUTPUT, lift.JS, 'scripts/frame_fit.py', 'scripts/contact_fit.py',
             'scripts/posture_path.py', 'scripts/entry_panels.py')}


def orientations(run):
    # Use the same row-vector convention as frame_fit.project. Both pitch
    # angles are world rotations. Remove lower rotation before registration.
    registration = lift.frame.registration(120)[0]

    def turn(angle):
        return lift.frame.g.fit.rotation({'body_state_26': [0., 0., 0., *path.quaternion(angle)]})

    angles = run['angles']
    require([v[0] for v in angles] == list(range(0, 3001, 25)), 'Incomplete transfer')
    frames = np.array([turn(upper) @ (registration.T @ turn(lower)).T
                       for _, lower, upper in angles])
    expected = np.array([turn(upper-lower) @ registration for _, lower, upper in angles])
    np.testing.assert_allclose(frames, expected, rtol=0, atol=1e-12)
    np.testing.assert_allclose(np.linalg.det(frames), 1., rtol=0, atol=1e-12)
    degrees = np.degrees(np.arccos(np.clip(frames[:, 1, 1], -1., 1.)))
    require(abs(degrees[0] - np.degrees(angles[0][2])) < 1e-8, 'Unexpected initial registration')
    return frames.tolist(), degrees


def differences(rows, a, b, keys):
    return max(abs(r['runs'][a][k][m] - r['runs'][b][k][m])
               for r in rows for k in keys for m in METRICS)


def report():
    identity = sources()
    data = read(motion.OUTPUT)
    require((data['wearerKg'], data['gearKg'], data['profile'], data['angleColumns']) ==
            (120, 30, 'short', ['ms', 'lowerRad', 'upperRad']), 'Changed motion case')
    inputs, cases = [], []
    for run in data['runs']:
        require(all(run['checks'].values()), 'Failed motion check')
        frames, angles = orientations(run)
        # The original scorer always evaluates a replay both with and without
        # the upright drawing. Keep the first frame distinct from upright.
        inputs.extend(dict(frames=rows) for rows in (frames[:1], frames, frames[::2]))
        cases.append(dict(layout=run['layout'], lowerKg=run['lowerKg'], dt=run['dt'],
                          count=len(frames), tiltDeg=angles.tolist(), startDeg=float(angles[0]),
                          minDeg=float(min(angles)), maxDeg=float(max(angles))))
    payload = json.dumps(dict(cases=inputs), allow_nan=False)

    def score(index):
        return json.loads(subprocess.check_output(['node', lift.JS, str(index), '5'],
                          cwd=ROOT, input=payload, text=True, timeout=600))

    with ThreadPoolExecutor(max_workers=5) as pool:
        output = sorted([r for batch in pool.map(score, range(5)) for r in batch], key=lambda r: r['id'])
    old = read(lift.OUTPUT)['drawings']
    require([(r['id'], r['control']) for r in output] == [(r['id'], r['control']) for r in old]
            and len(old) == 13, 'Original 16-pose comparison changed')
    rows = []
    for row in output:
        runs = []
        for i in range(len(cases)):
            initial, full, sparse = row['runs'][3*i:3*i+3]
            require(initial['ascent']['local'] == 0, 'Single pose should have no local error')
            runs.append(dict(startPair=initial['withStanding'], moving=full['ascent'],
                             combined=full['withStanding'], everyOther=sparse['ascent']))
        rows.append(dict(id=row['id'], runs=runs))

    for i, case in enumerate(cases):
        scores = [r['runs'][i] for r in rows]
        for k in WINDOWS:
            case[k] = lift.summary([v[k] for v in scores])
        case['maxSamplingChange'] = max(abs(v['moving'][m] - v['everyOther'][m])
                                        for v in scores for m in METRICS)
        case['maxExtraLocal'] = max(v['combined']['local'] - v['startPair']['local'] for v in scores)
        case['startDominates'] = sum(v['startPair']['local'] > v['moving']['local'] for v in scores)
    grid = {}
    for label in ('prior', 'lower'):
        a, b = [i for i, case in enumerate(cases) if case['layout'] == label]
        require({cases[a]['dt'], cases[b]['dt']} == {.0005, .00025}, 'Missing grid')
        grid[label] = differences(rows, a, b, WINDOWS)
    require(all(sha256((ROOT/p).read_bytes()).hexdigest() == digest for p, digest in identity.items()),
            'Changed inputs during replay')
    return dict(sources=identity, wearerKg=120, gearKg=30, profile='short', sampleMs=25,
                gridChange=grid, cases=cases, drawings=rows, fitVerified=None, materialStrain=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    text = json.dumps(report(), separators=(',', ':'), allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text + '\n')
