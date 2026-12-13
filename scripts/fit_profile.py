"""One analytical waist section of the drawing. Aggregate output only."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from pathlib import Path

from scripts import fit_forms as forms

ROOT = forms.ROOT
PROTOCOL = ROOT/'work/fit-profile-v1/protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())
MODES = ('straight', 'fixed', 'hip')
GAP = 10


def sources():
    sweep = json.loads((ROOT/'work/fit-sweep-v1/summary.json').read_bytes())
    selected = ['scripts/fit_forms.py', 'scripts/fit_study.py', 'scripts/adjustment_study.py',
                'project/adjustment.json', 'work/fit-forms-v1/protocol.json']
    if any(sha256((ROOT/p).read_bytes()).hexdigest() != sweep['hashes'][p] for p in selected):
        raise ValueError('Different survey source or grid')
    names = selected+['work/fit-sweep-v1/summary.json', 'scripts/fit_profile.py',
                      PROTOCOL.relative_to(ROOT).as_posix()]
    return {p: sha256((ROOT/p).read_bytes()).hexdigest() for p in names}


def allocation(dimensions):
    """Match sum of added areas divided by pi. Input pairs are (hip minus waist, depth)."""
    radii = [F(d, 2)+GAP for _, d in dimensions]
    positive = [max(0, h) for h, _ in dimensions]
    denominator = sum(z*p for z, p in zip(radii, positive, strict=True))
    if denominator <= 0:
        raise ValueError('No positive breadth differences to allocate')
    k = 5*sum(radii)/denominator
    added = dict(straight=[0]*len(radii), fixed=[5]*len(radii), hip=[k*p for p in positive])
    areas = {m: sum(z*x for z, x in zip(radii, v, strict=True))/len(radii) for m, v in added.items()}
    if areas['fixed'] != areas['hip']:
        raise ValueError('Added areas differ')
    budget = dict(k=float(k), exactK=str(k), meanAddedAreaMm2={k: math.pi*float(v) for k, v in areas.items()},
                  meanIncreaseMm={k: float(F(sum(v),len(v))) for k, v in added.items()},
                  maximumIncreaseMm={k: float(max(v)) for k, v in added.items()})
    return added, budget


def signed_gaps(dimensions, delta, alpha, beta):
    # Subtract radii before converting to floating point. Zero counts as contact.
    a, b = F(str(alpha)), F(str(beta))
    return [(GAP+dx-a*h/2, GAP-b*d/2)
            for (h, d), dx in zip(dimensions, delta, strict=True)]


def metrics(gaps):
    lateral, depth = zip(*gaps)
    errors = sorted(abs(x-GAP) for x in lateral)
    return dict(contact=sum(min(x,z) <= 0 for x,z in gaps),
                lateral=sum(x <= 0 for x in lateral), depth=sum(z <= 0 for z in depth),
                bothAxes=sum(max(x,z) <= 0 for x,z in gaps),
                minGapMm=float(min(min(lateral),min(depth))),
                minLateralMm=float(min(lateral)), minDepthMm=float(min(depth)),
                maxLateralMm=float(max(lateral)), maxExcessMm=float(max(0,max(lateral)-GAP)),
                meanAbsoluteMm=float(sum(errors)/len(errors)),
                p95AbsoluteMm=float(forms.rank(errors,95)), worstAbsoluteMm=float(errors[-1]))


def changes(old, new):
    totals = dict(newContact=0, removedContact=0, newLateral=0, removedLateral=0,
                  worseAbsolute=0, betterAbsolute=0, smallerLateral=0, smallerMinimum=0)
    for (x,z), (u,v) in zip(old,new,strict=True):
        if v != z:
            raise ValueError('Depth changed')
        totals['newContact'] += min(u,v) <= 0 < min(x,z)
        totals['removedContact'] += min(x,z) <= 0 < min(u,v)
        totals['newLateral'] += u <= 0 < x
        totals['removedLateral'] += x <= 0 < u
        totals['worseAbsolute'] += abs(u-GAP) > abs(x-GAP)
        totals['betterAbsolute'] += abs(u-GAP) < abs(x-GAP)
        totals['smallerLateral'] += u < x
        totals['smallerMinimum'] += min(u,v) < min(x,z)
    return totals


def compare(dimensions, added, alpha, beta):
    gaps = {k: signed_gaps(dimensions, added[k], alpha, beta) for k in MODES}
    stats = {k: metrics(gaps[k]) for k in MODES}
    paired = {name:changes(gaps[old],gaps[new]) for name,old,new in (
        ('fixedVsStraight','straight','fixed'), ('hipVsStraight','straight','hip'), ('hipVsFixed','fixed','hip'))}
    return dict(alpha=alpha, beta=beta, **stats, paired=paired)


def report():
    before = sources()
    rows = forms.survey()
    groups = forms.group(rows, forms.source_grid())
    dimensions = [(r['hipWidth']-r['waistWidth'],r['waistDepth']) for r in rows]
    added, budget = allocation(dimensions)
    cases = [compare(dimensions,added,a,b) for a in PLAN['alpha'] for b in PLAN['beta']]
    if len(cases) != 9 or before != sources():
        raise ValueError('Incomplete comparison or changed inputs')
    decision = all(row['hip'][key] < row['fixed'][key]
                   for row in cases for key in ('lateral','meanAbsoluteMm'))
    return dict(scope='Single waist slice of a synthetic drawing. No mesh or physical fit result.',
                hashes=before, surveySha256={k:v[1] for k,v in forms.fit_study.FILES.items()},
                n=len(rows), gridCells=len(groups), sectionYmm=-44, referenceGapMm=GAP,
                budget=budget, cases=cases, favourHipForVisualStudy=decision)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output path required')
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
    print(result['budget'], result['favourHipForVisualStudy'])
