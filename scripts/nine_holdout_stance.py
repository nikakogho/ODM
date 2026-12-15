"""Join ten-pose storage and static balance on the reserved survey drawings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_trim_holdout as hold, nine_trim_stance as base

ROOT, read, require = base.ROOT, base.read, base.require
OUTPUT = 'project/nine-holdout-stance.json'
DESIGNS = ('original', 'trimmed')
PLANES = """
const fs=require('node:fs'), boxes=require('./scripts/nine_boxes');
const profiles=JSON.parse(fs.readFileSync(0,'utf8'));
process.stdout.write(JSON.stringify(profiles.map(p=>boxes.setting(p)+10)));
"""


def sources():
    keys = (hold.OUTPUT, base.OUTPUT, base.stance.OUTPUT, hold.study.REGION, hold.TRIM,
            'scripts/nine_holdout_stance.py', 'scripts/nine_trim_holdout.py', 'scripts/nine_trim_stance.py',
            'scripts/nine_region_stance.py', 'scripts/nine_boxes.js')
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in keys}


def sample_masks(folder):
    """Private ordered rows and clear index sets. Never export individual records."""
    ref = read(hold.OUTPUT)
    require((folder/'selection.txt').read_text().strip() == ref['selectionDigest'] == hold.FROZEN
            and ref['developmentOverlap'] == 0 and ref['sources'] == hold.sources()
            and ref['workerHash'] == hold.study.HASH, 'Changed holdout')
    require(ref['queries']['inside'] == ref['queries']['unresolved'] == 0 and
            ref['queries']['outside'] > 0, 'Need drawing-level interior checks')
    shapes = [read(k) for k in (hold.study.REGION, hold.TRIM)]
    pairs = [hold.study.mirrored(s['cells'], s['dims']) for s in shapes]
    profiles, flags = [], []
    for start, args in hold.batches():
        batch = json.loads((folder/f'{start}.json').read_bytes())
        require(batch['worker'] == ref['workerHash'] and batch['digest'] == hold.study.replay.DIGEST(args)
                and start == len(profiles), 'Changed batch or order')
        for profile, record in zip(args['tasks'], batch['rows'], strict=True):
            profiles.append(profile)
            cases = [[hold.study.classify(pair, *frame) for pair in pairs]
                     for frame in hold.study.decode(record)]
            require(len(cases) == 10, 'Incomplete pose list')
            cases.append([set.union(*seq) for seq in zip(*cases, strict=True)])
            flags.append(cases)
    require(len(profiles) == 128, 'Incomplete holdout')
    for name, cases, old in zip([*range(10), 'all'], zip(*flags, strict=True), ref['rows'], strict=True):
        a, b = zip(*cases, strict=True)
        require(hold.summarize(name, a, b) == old, 'Changed storage classification')
    storage = {k: {i for i, poses in enumerate(flags) if 'surface' not in poses[-1][j]}
               for j, k in enumerate(DESIGNS)}
    survey = hold.pick.pilot.survey
    population = survey.survey()
    planes = json.loads(subprocess.check_output(['node', '-e', PLANES], cwd=ROOT, text=True,
                        input=json.dumps(profiles, allow_nan=False), timeout=60))
    sample = []
    for i, profile, plane in zip(hold.indices(), profiles, planes, strict=True):
        raw = population[i]
        require(profile == {k: raw[k] for k in survey.rig.MM} and 600 <= raw['mass'] <= 1200
                and plane > 0 and plane % 5 == 0, 'Lost paired measurements')
        sample.append(dict(kg=raw['mass']/10, profile=profile, planeMm=plane))
    return sample, storage


def evaluate(folder):
    """Private join utility for subsequent pose or geometry masks in the same order."""
    sample, storage = sample_masks(folder)
    ref = read(base.OUTPUT)
    checked, frames = base.stance.controls()
    require(ref['sources'] == base.sources() and ref['storedKg'] == [v['storedKg'] for v in checked]
            and ref['gearKg'] == frames[0][0].gear and ref['addedKg'] == base.stance.ADDED
            and ref['oldDepthMm'] == base.depth(read(hold.study.REGION))
            and ref['newDepthMm'] == base.depth(read(hold.TRIM)), 'Changed reference')
    moved = [[base.reframe(f, s, ref['oldDepthMm'], ref['newDepthMm']) for f in fs]
             for s, fs in zip(ref['storedKg'], frames, strict=True)]
    scores = dict(original=base.evaluate(sample, frames), trimmed=base.evaluate(sample, moved))
    return sample, storage, scores


def combine(storage, scores):
    ids = set(range(len(scores['original'])))
    require(storage['original'] <= storage['trimmed'] <= ids and len(scores['trimmed']) == len(ids),
            'Changed shape ordering or scores')
    rows, passes = [], []
    for case in DESIGNS:
        eligible, values = storage[case], scores[case]
        passing = {i for i in eligible if values[i][0] == 60}
        rows.append(dict(case=case, all128=base.summary(values, ids), matched=base.summary(values, eligible),
                         missStorage=len(ids-eligible), missStanding=len(eligible-passing)))
        passes.append(passing)
    old, new = passes
    return dict(rows=rows, retained=len(old & new), lost=len(old-new), gained=len(new-old))


def report(folder):
    pins = sources()
    _, storage, scores = evaluate(folder)
    ref = read(base.OUTPUT)
    result = combine(storage, scores)
    require(pins == sources(), 'Changed inputs')
    return dict(sources=pins, gearKg=ref['gearKg'], addedKg=ref['addedKg'], storedKg=ref['storedKg'],
                wearerKg=ref['wearerKg'], poses=10, **result, baseline=None, physicalFit=None,
                actualPacking=None, adjustmentVerified=None, loadedMotion=None,
                scope='Separate 128 drawings. Storage checks only ten previously selected poses. '
                      'Four frozen load cases and nine static templates. No general harness screen.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    data = report(args.folder)
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(data, fp, allow_nan=False, indent=2)
        fp.write('\n')
