"""Compare waist polygons with a third survey measurement. Output aggregates only."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median

from scripts import fit_forms as forms

ROOT = forms.ROOT
PLAN = ROOT/'work/fit-perimeter-v1/protocol.json'
FINE = 4096


@lru_cache(maxsize=3)
def quadrants(n):
    # Cache angles only. Four equal quadrants of chords between adjacent vertices.
    if not isinstance(n, int) or n < 4 or n % 4:
        raise ValueError('Expected a positive multiple of four')
    return tuple((math.cos(t), math.sin(t)) for t in ((2*i+1)*math.pi/n for i in range(n//4)))


def perimeter(a, b, n):
    if not all(math.isfinite(x) and x > 0 for x in (a,b)):
        raise ValueError('Expected positive finite radii')
    quarter = math.fsum(math.hypot(a*c, b*s) for c,s in quadrants(n))
    return 8*math.sin(math.pi/n)*quarter


def describe(errors):
    absolute = sorted(map(abs,errors))
    return dict(medianSignedMm=median(errors), meanAbsoluteMm=math.fsum(absolute)/len(errors),
                p95AbsoluteMm=forms.rank(absolute,95), worstAbsoluteMm=absolute[-1],
                negative=sum(e < 0 for e in errors), zero=sum(e == 0 for e in errors),
                positive=sum(e > 0 for e in errors), recordedAtLeast=sum(e <= 0 for e in errors))


def compare(rows, vertices, offset):
    original, fine = [], []
    for r in rows:
        a = r['waistWidth']/2+offset
        b = r['waistDepth']/2+offset
        tape = r['waistCircumference']
        original.append(perimeter(a,b,vertices)-tape)
        fine.append(perimeter(a,b,FINE)-tape)
    pairs = list(zip(original,fine,strict=True))
    return dict(vertices=vertices, offsetMm=offset, polygon=describe(original), fine=describe(fine),
                maxDiscretizationDifferenceMm=max(abs(y-x) for x,y in pairs),
                onlyPolygon=sum(x <= 0 < y for x,y in pairs), onlyFine=sum(y <= 0 < x for x,y in pairs))


def sources():
    sweep = json.loads((ROOT/'work/fit-sweep-v1/summary.json').read_bytes())
    names = ['desk/fit-model.js','scripts/fit_forms.py','scripts/fit_study.py',
             'scripts/adjustment_study.py','project/adjustment.json','work/fit-forms-v1/protocol.json']
    paths = names+['work/fit-sweep-v1/summary.json','scripts/fit_perimeter.py',PLAN.relative_to(ROOT).as_posix()]
    result = {p:sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
    if any(result[p] != sweep['hashes'][p] for p in names):
        raise ValueError('Drawing or survey source changed')
    return result


def report():
    before = sources()
    rows = forms.survey()
    groups = forms.group(rows,forms.source_grid())
    body, liner = compare(rows,52,0), compare(rows,80,10)
    if before != sources():
        raise ValueError('Study inputs changed')
    return dict(scope=json.loads(PLAN.read_bytes())['limit'], hashes=before,
                surveySha256={k:v[1] for k,v in forms.fit_study.FILES.items()},
                n=len(rows), gridCells=len(groups), yMm=0, fineVertices=FINE, body=body, liner=liner)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output path required')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as fp:
        json.dump(result,fp,indent=2,allow_nan=False)
        fp.write('\n')
    print(result['body'], result['liner'])
