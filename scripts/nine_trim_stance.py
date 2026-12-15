"""Recheck the same 60-pose cohort after trimming the common storage region."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import fsum
from pathlib import Path

from scripts import nine_region_joint as joint, nine_region_trim as trim

ROOT, read, require = joint.ROOT, joint.read, joint.require
stance = joint.stance
OUTPUT = 'project/nine-trim-stance.json'


def sources():
    keys = (trim.OUTPUT, joint.OUTPUT, joint.study.REGION, stance.OUTPUT, stance.MASS,
            'scripts/nine_region_trim.py', 'scripts/nine_region_joint.py',
            'scripts/nine_region_stance.py', 'scripts/nine_trim_stance.py')
    return {k: sha256((ROOT/k).read_bytes()).hexdigest() for k in keys}


def depth(data):
    pitch = data['stepMm']
    centres = [data['originMm'][2]+pitch*(data['offsets'][2]+z+.5) for _, _, z in data['cells']]
    return fsum(centres)/len(centres)


def reframe(frame, stored, before, after):
    """The frozen active share stays in place. Both arguments for depth are mm."""
    require(0 <= stored <= .82, 'Changed 10 m ledger')
    change = (stored+stance.ADDED)*(after-before)/1000
    return replace(frame, frame_moment=frame.frame_moment+change)


def evaluate(sample, frames):
    result = []
    for group in zip(*(stance.score(sample, f) for f in frames), strict=True):
        thresholds, margins, paired = zip(*group, strict=True)
        result.append((stance.fit.joint(list(thresholds)), min(margins), min(paired)))
    return result


def summary(scores, ids):
    require(ids, 'Empty cohort')
    return dict(drawings=len(ids), pass60=sum(scores[i][0] == 60 for i in ids),
                minimumKg=stance.fit.joint([scores[i][0] for i in ids]),
                pairedPass=sum(scores[i][2] > stance.fit.EPS_MM for i in ids),
                worst60Mm=min(scores[i][1] for i in ids),
                worstPairedMm=min(scores[i][2] for i in ids))


def report(ten, turns, survey, cache):
    pins = sources()
    reference = read(joint.OUTPUT)
    base = reference['rows']['all']
    original, shape = read(joint.study.REGION), read(trim.OUTPUT)
    mass = read(stance.MASS)
    demand, = [r for r in mass['matches'] if r['addedKg'] == stance.ADDED]
    require(shape['rows']['all']['storage60'] == 128 and len(reference['poses']) == 60,
            'Individual matching masks required if any drawing fails storage')
    require(demand['cellsPerSide'] == 338 <= len(shape['cells']) and
            len(set(map(tuple, shape['cells']))) == len(shape['cells']) and
            set(map(tuple, shape['cells'])) < set(map(tuple, original['cells'])) and
            all(shape[k] == original[k] for k in ('dims', 'offsets', 'stepMm', 'originMm')),
            'Changed shape, grid or capacity')
    before, after = depth(original), depth(shape)
    require(abs(before-mass['region']['centreMm'][1]) < 1e-9 and
            reference['sources'] == joint.sources() and base['storage10'] == base['storage60'] and
            len(reference['poses']) == 60, 'Changed baseline')
    # Additional poses can remove drawings but cannot restore them. Equal
    # counts for the two nested sets identify the same retained drawings.
    _, storage, clear, standing, extra = joint.controls(ten, turns, survey, cache)
    geometry = clear-set.union(*extra.values())
    old = geometry & storage & standing
    require(len(old) == base['joint60'] == 89 and len(geometry) == base['geometry60'] and
            len(geometry & storage) == base['matched60'], 'Changed joint cohort')
    sample, _ = joint.pair.masks(turns)
    checked, frames = stance.controls()
    stored = [r['storedKg'] for r in checked]
    shifted = [[reframe(f, kg, before, after) for f in group]
               for kg, group in zip(stored, frames, strict=True)]
    ids = set(range(128))
    rows = []
    for label, cases, eligible in [('original', frames, geometry & storage),
                                   ('trimmed', shifted, geometry)]:
        values = evaluate(sample, cases)
        passed = {i for i in ids if values[i][0] == 60}
        if label == 'original':
            require(passed == standing, 'Changed original standing cohort')
        combined = eligible & passed
        rows.append(dict(case=label, all128=summary(values, ids), matched=summary(values, eligible),
                         old89=summary(values, old), retained=len(combined & old),
                         lost=len(old-combined), gained=len(combined-old),
                         missGeometry=len(ids-geometry), missStorage=len(geometry-eligible),
                         missStanding=len(eligible-combined)))
    require(pins == sources(), 'Changed inputs')
    return dict(sources=pins, gearKg=frames[0][0].gear, addedKg=stance.ADDED, storedKg=stored,
                oldDepthMm=before, newDepthMm=after, cellsPerSide=len(shape['cells']),
                neededCells=demand['cellsPerSide'], wearerKg=[60, 120], poses=60, rows=rows,
                actualPacking=None, physicalFit=None, adjustmentVerified=None, loadedMotion=None,
                scope='Same survey drawings used for trimming and assessment. Floor only. '
                      'Uniform contents and enclosure over the retained cells at four frozen 22 s allocations.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('ten', 'turns', 'survey', 'cache', 'output'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report(args.ten, args.turns, args.survey, args.cache)
    with args.output.open('x', encoding='utf8', newline='\n') as fp:
        json.dump(result, fp, allow_nan=False, indent=2)
        fp.write('\n')
