"""Check the two chest curves on the same upright drawings with different arm angles."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_chest_dip as dip, nine_chest_arm as arm

ROOT, read, require, pilot = dip.ROOT, dip.read, dip.require, dip.pilot
JS = 'scripts/nine_chest_angles.js'
OUTPUT = 'project/nine-chest-angles.json'
ANGLES = dict(original=0, closer=-5, wider=5)
GRIDS = dip.GRIDS
CURVES = ('before', 'after')


def sources():
    pins = {}
    for source in (dip, arm):
        check = source.sources()
        require(check == read(source.OUTPUT)['sources'], 'Changed '+source.OUTPUT)
        pins.update(check)
    for name in (dip.OUTPUT, arm.OUTPUT, JS, 'scripts/nine_chest_angles.py'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pins


def evaluate(tasks):
    def run(group):
        data = json.loads(subprocess.check_output(['node', JS], cwd=ROOT, text=True,
                          input=json.dumps(group, allow_nan=False), timeout=240))
        require(len(data) == len(group), 'Missing drawing')
        return data

    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = pool.map(run, [tasks[i:i+8] for i in range(0, len(tasks), 8)])
        return [row for group in groups for row in group]


def mannequin(rows, angle, curve, mesh):
    grids = GRIDS if mesh == 'either' else (mesh,)
    sides = {(i, s): [row[g][angle][curve]['mannequin'][s] for g in grids]
             for i, row in enumerate(rows) for s in ('L', 'R')}

    def flagged(field, conditional=False):
        return {k for k, checks in sides.items()
                if any(c[field] and (not conditional or c['hit']) for c in checks)}

    def count(a):
        return dict(sides=len(a), drawings=len({i for i, _ in a}))

    hits = flagged('hit')
    local = flagged('atColumns')
    require(local <= flagged('atBand', True) <= hits, 'Inconsistent arm overlap')
    return dict(anywhere=count(flagged('anywhere')), atBand=count(flagged('atBand')),
                hits=count(hits), hitAtBand=count(flagged('atBand', True)),
                atColumns=count(local), clearAtColumns=count(hits-local))


def section(rows, angle):
    sample = [{g: [r[g][angle]] for g in GRIDS} for r in rows]
    out = dip.compare(sample, [0])
    out['mannequin'] = {g: {c: mannequin(rows, angle, c, g) for c in CURVES}
                         for g in (*GRIDS, 'either')}
    for g in out['mannequin'].values():
        require(g['before']['anywhere'] == g['after']['anywhere'], 'Changed mannequin')
    if angle != 'original':
        # Separate pose-induced flags from those introduced by changing the curve.
        out['vsOriginal'] = {}
        for c in CURVES:
            posed = [{g: [dict(before=r[g]['original'][c], after=r[g][angle][c])]
                      for g in GRIDS} for r in rows]
            check = dip.compare(posed, [0])
            out['vsOriginal'][c] = {k: check[k]['either'] for k in ('combined', 'chestArm', 'equipment')}
    return out


def report():
    pins = sources()
    old = read(dip.OUTPUT)
    population = pilot.survey.survey()
    selected = [{k: population[i][k] for k in pilot.survey.rig.MM}
                for i in pilot.indices(len(population))]
    require(len(population) == old['eligible'] and len(selected) == old['drawings'] == 64
            and old['seed'] == pilot.SEED, 'Changed sample')
    rows = evaluate(selected)
    require(Counter(str(r['depth']) for r in rows) ==
            read(dip.prior.fit.OUTPUT)['adjustedMmCounts'], 'Changed standing depth')
    groups = {key: section(rows, key) for key in ANGLES}
    control = groups['original']
    require({k: control[k] for k in old['upright']} == old['upright'], 'Changed upright controls')
    archived = read(arm.OUTPUT)['upright']['all']
    for g, metrics in control['mannequin'].items():
        for key, path in [('hits', None), ('atColumns', 'atColumns'), ('hitAtBand', 'atBand'),
                          ('clearAtColumns', 'clearAtColumns')]:
            target = archived[g][path] if path else archived[g]
            require(all(v == target[k] for k, v in metrics['before'][key].items()),
                    'Changed arm/trunk control')
    require(sources() == pins, 'Changed sources')
    return dict(sources=pins, eligible=len(population), seed=pilot.SEED, drawings=len(rows),
                offsetMm=10, dips=old['dips'], anglesDeg=ANGLES, controlsMatched=True,
                scope='Standing only. Both upper arms rotate equally relative to standing. '
                      'Forearms, hands and thumbs translate with the elbows. '
                      'All other geometry and the original equipment setting stay fixed.',
                metrics=old['metrics'],
                mannequinMeaning='Upper arm vs trunk crossings anywhere or in the chest band height '
                                  'envelope (atBand). Hits count chest vs upper arm. hitAtBand '
                                  'and atColumns require a trunk crossing on the same side and mesh '
                                  'in the whole band height span or just the hit columns respectively. '
                                  'Self-crossings of the mannequin are separate from harness flags.',
                vsOriginalMeaning='Within each chest curve, before and after compare the original '
                                  'arm angle to the specified angle, using either mesh.',
                **groups, loadedMotion=None, fitVerified=None)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new path')
    text = json.dumps(report(), indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        stream.write(text+'\n')
