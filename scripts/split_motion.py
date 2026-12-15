"""Compare the first three seconds of two allocations in the existing virtual climb."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from math import degrees
from pathlib import Path
from unittest.mock import patch

from scripts import entry_length as line
from scripts import shape_climb as shapes

ROOT, read, require, climb = shapes.ROOT, shapes.read, shapes.require, shapes.climb
OUTPUT = 'project/split-motion.json'
LAYOUT = 'project/layout-split.json'
KG, PROFILE, END = 120, 'short', 3.


def sources():
    require(shapes.sources() == read(shapes.OUTPUT)['sources'], 'Changed original ascent')
    split = read(LAYOUT)
    files = [LAYOUT, shapes.OUTPUT, line.OUTPUT, 'scripts/split_motion.py',
             'scripts/continuous_climb.py', 'scripts/timed_floor.py', 'scripts/entry_length.py',
             'scripts/floor_drive.py', 'scripts/foot_response.py', 'scripts/layout_split.py']
    pinned = {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in files}
    for key, digest in split['sources'].items():
        require(sha256((ROOT/key).read_bytes()).hexdigest() == digest, 'Changed layout input')
    return pinned


def prepare(label):
    # Rebuild both the inertial body and the static model for the same allocation.
    layout = read(LAYOUT)
    ref, = [r for r in layout['trials'] if
            (r['kg'], r['profile'], r['layout']) == (KG, PROFILE, label)]
    below = ref['lowerGearKg']
    path = climb.timed.path
    original = path.prior.hold.reference()[:3]
    shape = path.pitch.floor.shapes()[PROFILE]
    model = path.pitch.Model(**next(r['model'] for r in read(path.OUTPUT)['cases']
                                    if (r['kg'], r['profile']) == (KG, PROFILE)))
    with path.h.run.replay.inputs() as dirs:
        cfg = path.h.config(dirs['reference'], KG, .001)
    require(cfg['person'] == dict(mass_kg=KG, lower_fraction=.55)
            and cfg['equipment'] == dict(mass_kg=30., lower_fraction=7.01/30), 'Changed control')
    cfg['equipment']['lower_fraction'] = below/30
    ctx = climb.floor.kernel.experiment(original, cfg, KG, shape)
    body = ctx[0].i21.a5b.body
    m = replace(model, upperMass=body.upper_mass_kg)
    require(abs(m.upperMass - KG*.45 - ref['upperGearKg']) < 1e-9
            and abs(body.lower_mass_kg - KG*.55 - below) < 1e-9, 'Allocation mismatch')
    # Match the historical fine-grid endpoint. The standing pose is solved
    # separately by floor_drive.standing in the actual motion loop.
    anchor = path.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0] - cfg['geometry']['left_eye_lower_local_m'][0]
    poses = list(line.study.slip.solve(m, .3, 1000))
    require([poses[p['perThousand']]['mode'] for p in ref['friction'][0]['probes']]
            == [p['edge'] for p in ref['friction'][0]['probes']], 'Static contact changed')
    length = line.measure(m, poses[-1], 1., cfg['cable'], dx)[0]*1000
    if label == 'prior':
        old, = [r for r in read(line.OUTPUT)['cases'] if
                (r['kg'], r['profile'], r['mu']) == (KG, PROFILE, .3)]
        require(m == model and length == old['fine']['endMm'], 'Reference changed')
    return ctx, m, cfg, length/1000


def run(job):
    label, dt = job
    ctx, m, cfg, match = prepare(label)
    below = 30*cfg['equipment']['lower_fraction']
    advance = climb.floor.advance
    frames, angles = [], []

    def observe(context, model, q, v, paid, speed, step, mu):
        out, row = advance(context, model, q, v, paid, speed, step, mu)
        rear, front, load = map(float, (row['rear'], row['front'], row['floor']))
        require(abs(rear + front - load) < 1e-7 and min(rear, front) >= -1e-7,
                'Unmatched reactions')
        edge = ('free' if row['mode'] == 'free' else 'both' if min(rear, front) > 1e-7
                else 'front' if front > rear else 'rear')
        if len(frames) % round(.025/step) == 0:
            angles.append([round(len(frames)*step*1000), float(q[2]), float(q[3])])
        frames.append(dict(ms=round(len(frames)*step*1000, 6), edge=edge, mode=row['mode'],
                           totalN=round(load, 8), rearN=round(rear, 8), frontN=round(front, 8),
                           tiltDeg=round(degrees(q[2] - model.flat), 8), paidMm=round(paid*1000, 8)))
        return out, row

    with patch.object(climb, 'initial', return_value=(ctx, m, cfg, match)), \
            patch.object(climb.floor, 'advance', observe), patch.object(climb, 'DURATION', END):
        result = climb.run((KG, PROFILE, dt))
    checked = 0
    if label == 'prior':
        old, = [r for r in read(shapes.OUTPUT)['runs'] if
                (r['kg'], r['profile'], r['dt']) == (KG, PROFILE, dt)]
        require(result['trace'] == [r for r in old['trace'] if r['s'] <= END]
                and result['events'] == [r for r in old['events'] if r['s'] <= END],
                'Original transfer did not reproduce')
        checked = len(result['trace'])
    changes = [r for i, r in enumerate(frames) if i == 0 or r['edge'] != frames[i-1]['edge']]
    first = next((i for i, r in enumerate(frames) if r['edge'] == 'free'), None)
    # Keep the entire last 25 ms of contact including any reversals, and
    # bracket the final crossing of each static comparison load without interpolation.
    end = first if first is not None else len(frames)-1
    brackets = []
    for n in (7.354988, 2.941995, 1.470998):
        index = next((i for i in range(end, 0, -1)
                      if frames[i-1]['totalN'] > n >= frames[i]['totalN']), None)
        brackets.append(dict(targetN=n, samples=frames[index-1:index+1] if index else []))
    stats = result['stats']
    checks = dict(duration=result['end'] == END, completed=result['stop'] is None,
                  acceleration=stats['maxAccelError'] < 1e-7, penetration=stats['maxDepthMm'] < 1e-6,
                  energy=stats['maxResidualJ'] < .005, drive=stats['maxDriveErrorJ'] < 1e-7,
                  support=stats['minWeakShareFree'] >= .1,
                  ledger=abs(result['packJ'] - result['dcJ'] - result['packLossJ']) < 1e-7)
    return dict(layout=label, lowerKg=round(below, 8), dt=dt, controlSamples=checked,
                matchedMm=round(match*1000, 8), start=frames[0], endS=result['end'],
                stop=result['stop'], events=result['events'], edges=changes, brackets=brackets,
                releaseMs=frames[first]['ms'] if first is not None else None,
                finalContact=frames[first-1] if first else None, finalGapMm=result['trace'][-1]['gapMm'],
                lastWindow=frames[max(0,end-round(.025/dt)):end+1], stats=stats,
                checks={k: bool(v) for k, v in checks.items()},
                angles=angles)


def report():
    pin = sources()
    results = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for label in ('prior', 'lower'):
            batch = list(pool.map(run, [(label, dt) for dt in climb.timed.STEPS], timeout=600))
            results.extend(batch)
            if any(not all(r['checks'].values()) for r in batch):
                break
    for key, digest in pin.items():
        require(sha256((ROOT/key).read_bytes()).hexdigest() == digest, 'Input changed during replay')
    return dict(sources=pin, wearerKg=KG, profile=PROFILE, gearKg=30, mu=.3, runs=results,
                angleColumns=['ms', 'lowerRad', 'upperRad'], installedKg=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = report()
    text = json.dumps(result, separators=(',', ':'), allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text + '\n')
