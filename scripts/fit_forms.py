"""Aggregate illustrative torso forms on the existing survey label grid."""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
from hashlib import sha256
import io
from itertools import combinations
import json
from pathlib import Path
from statistics import median
from urllib.request import urlopen

from scripts import adjustment_study, fit_study

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT/'work/fit-forms-v1/protocol.json'
PLAN = json.loads(PROTOCOL.read_bytes())
FIELDS = PLAN['mm']
LABELS = ('C6', 'D5', 'D4')


def source_grid():
    for name, digest in PLAN['sources'].items():
        if name == 'revision':
            if fit_study.REVISION != digest:
                raise ValueError('Changed survey revision')
        elif sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Changed grid or script '+name)
    data = json.loads((ROOT/'project/adjustment.json').read_bytes())
    grid, = [g for g in data['comparisons'] if g['levels'] == 9]
    return grid


def measure(row):
    values = {}
    for name, expression in FIELDS.items():
        first, *other = expression.split(' - ')
        values[name] = int(row[first])-sum(int(row[k]) for k in other)
    if min(values.values()) <= 0:
        raise ValueError('Invalid dimensions or landmark heights')
    return values


def survey():
    cases = []
    for name, (n, digest) in fit_study.FILES.items():
        with urlopen(f'{fit_study.MIRROR}/ANSUR%20II%20{name}%20Public.csv', timeout=30) as source:
            raw = source.read()
        fit_study.read_file(raw, n, digest)
        cases.extend(measure(r) for r in csv.DictReader(io.StringIO(raw.decode('latin-1')))
                     if 600 <= int(r['weightkg']) <= 1200)
    return cases


def group(rows, grid):
    waist, back = grid['intervals_mm']
    grouped = defaultdict(list)
    matrix = [[0]*9 for _ in range(9)]
    for row in rows:
        x = adjustment_study.label(row['waistCircumference'], *waist, 9)
        y = adjustment_study.label(row['backLength'], *back, 9)
        matrix[y][x] += 1
        grouped[chr(65+x)+str(y+1)].append(row)
    if matrix != grid['counts'] or len(rows) != 5428:
        raise ValueError('Sample differs from archived 9x9 counts')
    return grouped


def rank(ordered, p):
    return ordered[(len(ordered)*p-1)//100]


def describe(values):
    ordered = sorted(values)
    return dict(min=ordered[0], p10=rank(ordered, 10), median=median(ordered),
                p90=rank(ordered, 90), max=ordered[-1])


def summary(rows):
    return dict(n=len(rows), mm={k: describe(r[k] for r in rows) for k in FIELDS})


def within_cells(groups):
    # Weight a cell's p90-p10 once per observation belonging to that cell.
    spans = {k: [] for k in FIELDS}
    eligible = [rows for rows in groups.values() if len(rows) >= 30]
    for rows in eligible:
        for field, stats in summary(rows)['mm'].items():
            spans[field].extend([stats['p90']-stats['p10']]*len(rows))
    return dict(cellCount=len(eligible), n=sum(map(len, eligible)),
                medianP90MinusP10={k: median(v) for k, v in spans.items()})


def exact_matches(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row['waistCircumference'], row['backLength']].append(row)
    differences = {k: [] for k in FIELDS}
    for members in groups.values():
        for a, b in combinations(members, 2):
            for field in FIELDS:
                differences[field].append(abs(a[field]-b[field]))
    return dict(n=sum(len(v) for v in groups.values() if len(v) >= 2),
                pairs=len(differences['backLength']),
                absoluteDifferenceMm={k: dict(median=median(v), p90=rank(sorted(v), 90))
                                      for k, v in differences.items()})


def contrast(rows):
    def ratio(row):
        return Fraction(row['waistDepth'], row['waistWidth'])
    ratios = sorted(map(ratio, rows))
    first, third = rank(ratios, 25), rank(ratios, 75)
    wide = [row for row in rows if ratio(row) <= first]
    deep = [row for row in rows if ratio(row) >= third]
    if first >= third or min(len(wide), len(deep)) < 30:
        raise ValueError('Insufficient disjoint groups for the D5 contrast')
    return wide, deep, [float(first), float(third)]


def form(key, label, stats):
    return dict(id=key, label=label, n=stats['n'], **{k: v['median'] for k, v in stats['mm'].items()})


def report():
    grid = source_grid()
    rows = survey()
    groups = group(rows, grid)
    cells = {k: summary(groups[k]) for k in LABELS}
    wide, deep, bounds = contrast(groups['D5'])
    forms = [form(k, k, cells[k]) for k in LABELS]
    forms.extend([form('D5-wide', 'D5', summary(wide)), form('D5-deep', 'D5', summary(deep))])
    a, b = forms[-2:]
    return dict(scope=PLAN['scope'], units='mm', forms=forms, sample=summary(rows), cells=cells,
                ratioQuartilesD5=bounds,
                contrastConfirmed=a['waistWidth'] > b['waistWidth'] and a['waistDepth'] < b['waistDepth'],
                withinCells=within_cells(groups), exactMatches=exact_matches(rows),
                protocolSha256=sha256(PROTOCOL.read_bytes()).hexdigest(),
                surveySha256={k: v[1] for k, v in fit_study.FILES.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    result = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as fp:
        json.dump(result, fp, indent=2, allow_nan=False)
        fp.write('\n')
    print(result['forms'], result['withinCells'], result['exactMatches'])
