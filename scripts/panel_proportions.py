"""Freeze two geometric scale factors from one pose and score both postures."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.optimize import linprog

from scripts import stance_scale as single

ROOT, read, require = single.ROOT, single.read, single.require
JS = 'scripts/panel_proportions.js'
OUTPUT = 'project/panel-proportions.json'
CHOICES = ('uprightChoice', 'startChoice')
EPS = 1.e-6


def sources():
    require(single.sources() == read(single.OUTPUT)['sources'], 'Changed one-scale comparison')
    paths = (single.OUTPUT, single.entry.motion.OUTPUT, JS, 'scripts/panel_proportions.py',
             'scripts/path_axis.js', 'scripts/path_menu.js', 'scripts/fixed_targets.js')
    return {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}


def js(payload, *args):
    return json.loads(subprocess.check_output(['node', JS, *args], input=payload,
                      cwd=ROOT, text=True, timeout=600))


def choose(along, pose):
    # Each squared target/observation ratio is linear in squared transverse
    # and lengthwise scales. Minimize its range ratio by normalizing the low
    # end to 1, then centre the two extremes of observation/target about 1.
    coeff = np.column_stack((1-along, along))/pose[:, None]**2
    limits = np.vstack((np.column_stack((-coeff, np.zeros(len(pose)))),
                        np.column_stack((coeff, -np.ones(len(pose))))))
    rhs = np.repeat([-1., 0.], len(pose))
    solution = linprog([0., 0., 1.], A_ub=limits, b_ub=rhs, method='highs',
                       options={'primal_feasibility_tolerance': 1e-9, 'dual_feasibility_tolerance': 1e-9})
    require(solution.success and min(solution.x) > 0, 'Unresolved scale fit')
    width, length, high = np.sqrt(solution.x)
    factor = (1 + 1/high)/2
    pair = [float(width*factor), float(length*factor)]
    target = np.sqrt((1-along)*pair[0]**2 + along*pair[1]**2)
    error = pose/target-1
    require(abs(error.min() + error.max()) < 1e-7 and
            abs(error.max() - (high-1)/(high+1)) < 1e-7, 'Unbalanced extrema')
    return pair


def score(target, standing, moving):
    def peak(v):
        return float(100*np.max(np.abs(np.array(v)/target - 1)))
    a = peak(standing)
    b = max(peak(moving['low']), peak(moving['high']))
    return dict(upright=a, moving=b, combined=max(a,b))


def summarize(rows):
    summary = {}
    for scene in single.SCENES:
        delta = [v['change'][scene] for v in rows]
        summary[scene] = dict(worst=max(v['scores'][scene] for v in rows),
                              improved=sum(x < -EPS for x in delta),
                              tied=sum(abs(x) <= EPS for x in delta), worse=sum(x > EPS for x in delta))
    summary['bothBetter'] = sum(max(v['change'][s] for s in ('upright','moving')) < -EPS for v in rows)
    summary['eitherWorse'] = sum(max(v['change'][s] for s in ('upright','moving')) > EPS for v in rows)
    return summary


def report():
    pin = sources()
    previous = read(single.OUTPUT)
    motion = read(single.entry.motion.OUTPUT)['runs']
    payload = json.dumps(dict(runs=[single.entry.orientations(r)[0] for r in motion]), allow_nan=False)
    with ThreadPoolExecutor(max_workers=5) as pool:
        batches = pool.map(lambda i: js(payload, str(i), '5'), range(5))
        raw = sorted([r for batch in batches for r in batch], key=lambda r: r['id'])
    along = np.array(js('{"choices":[]}')['along'])
    require(len(raw) == 13 and len(along) == 560 and min(along) >= 0 and max(along) <= 1,
            'Inconsistent projections')
    # Select from the one allowed pose only. Rebuild the actual reference grid
    # for every selected pair, including all diagonal edges, before scoring.
    selected = {}
    for row in raw:
        for i, pose in enumerate([row['standing']] + [r['first'] for r in row['moving']]):
            selected[row['id'], i] = choose(along, np.array(pose))
    targets = js(json.dumps(dict(choices=list(selected.values()))))['targets']
    rebuilt = dict(zip(selected, targets, strict=True))
    maximum = 0.
    for k, (w, length) in selected.items():
        actual = np.array(rebuilt[k])
        diff = np.max(np.abs(actual - np.sqrt((1-along)*w*w + along*length*length)))
        maximum = max(maximum, float(diff))
    require(maximum < 1e-10, 'Targets disagree with transformed vertices')
    drawings = []
    for row, ref in zip(raw, previous['drawings'], strict=True):
        require(row['id'] == ref['id'], 'Mismatched drawings')
        runs = []
        for i, (moving, old) in enumerate(zip(row['moving'], ref['runs'], strict=True)):
            trial = {}
            for key, index in zip(CHOICES, (0, i+1), strict=True):
                which = (row['id'], index)
                control = score(old[key]['scale'], row['standing'], moving)
                scores = score(rebuilt[which], row['standing'], moving)
                require(all(abs(control[s]-old[key][s]) < 1e-8 for s in single.SCENES),
                        'Changed one-scale control')
                change = {s: scores[s]-control[s] for s in single.SCENES}
                trial[key] = dict(pair=selected[which], scores=scores, change=change)
            runs.append(trial)
        drawings.append(dict(id=row['id'], runs=runs))

    cases = []
    for i, r in enumerate(motion):
        cases.append(dict(layout=r['layout'], dt=r['dt'], lowerKg=r['lowerKg'],
                          **{k: summarize([d['runs'][i][k] for d in drawings]) for k in CHOICES}))
    grid = {}
    for label in ('prior','lower'):
        i, j = [k for k, c in enumerate(cases) if c['layout'] == label]
        pairs = [(d['runs'][i][k][v][s], d['runs'][j][k][v][s]) for d in drawings
                 for k in CHOICES for v in ('scores','change') for s in single.SCENES]
        def sign(x):
            return (x > EPS) - (x < -EPS)
        grid[label] = dict(maxDifference=max(abs(a-b) for a,b in pairs),
                           flips=sum(sign(a) != sign(b) for a,b in pairs))
    require(all(sha256((ROOT/p).read_bytes()).hexdigest() == h for p,h in pin.items()), 'Changed sources')
    return dict(sources=pin, cases=cases, drawings=drawings, grid=grid, maxTargetDifference=maximum,
                wearerKg=previous['wearerKg'], gearKg=previous['gearKg'], fitVerified=None, materialStrain=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    text = json.dumps(report(), separators=(',', ':'), allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text + '\n')
