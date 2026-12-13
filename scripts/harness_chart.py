"""Aggregate comparison of Hsiao et al. Figure 5 against section 5.3."""
import csv
import io
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from urllib.request import urlopen

from scripts import fit_study

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT/'work/harness-chart-v1/protocol.json').read_bytes())
FIELDS = ('waistcircumference', 'thighcircumference', 'waistbacklength',
          'hipbreadth', 'chestbreadth', 'chestdepth')
# Intercept, mass coefficient, height coefficient in thousandths. At p=.5,
# the logistic exponent is zero. Multiply by 10 for tenths of kg and mm.
CHART = {
    'FEMALE': ((-9714, 156, 11), (16807, -654, 292)),
    'MALE': ((-22427, 239, 33), (25249, -117, -65)),
}
DOMAIN = {'FEMALE': (200, 1800, 1200, 2000), 'MALE': (400, 2000, 1400, 2200)}
SHORTCUT = {'FEMALE': (510, 970), 'MALE': (700, 1130)}


def region(a, b):
    if a <= 0 and b <= 0:
        raise ValueError('Overlapping extreme regions')
    if not a:
        return 'SM'
    if not b:
        return 'ML'
    return 'S' if a < 0 else 'L' if b < 0 else 'M'


def chart(file, mass, height):
    a, b, c, d = DOMAIN[file]
    if not (a <= mass <= b and c <= height <= d):
        raise ValueError('Outside plot')
    return region(*(10*x + m*mass + h*height for x, m, h in CHART[file]))


def shortcut(file, mass):
    low, high = SHORTCUT[file]
    return region(mass-low, high-mass)


def survey(file):
    with urlopen(f"{fit_study.MIRROR}/ANSUR%20II%20{file}%20Public.csv", timeout=30) as response:
        raw = response.read()
    fit_study.read_file(raw, *fit_study.FILES[file])
    for r in csv.DictReader(io.StringIO(raw.decode('latin-1'))):
        kg10 = int(r['weightkg'])
        if 600 <= kg10 <= 1200:
            yield kg10, int(r['stature']), tuple(int(r[f]) for f in FIELDS)


def spans(rows):
    if len(rows) < 30:
        return None
    def gap(values):
        ordered = sorted(values)
        return ordered[(9*len(values)-1)//10]-ordered[(len(values)-1)//10]
    return dict(zip(FIELDS, (gap(col) for col in zip(*rows, strict=True)), strict=True))


def analyse(file, rows):
    groups = defaultdict(list)
    counts = Counter()
    changed = ambiguous = boundary = sensitive = n = 0
    for m, h, dims in rows:
        if len(dims) != len(FIELDS) or min(dims) <= 0:
            raise ValueError('Invalid measurements')
        a, b = chart(file, m, h), shortcut(file, m)
        counts[a+' to '+b] += 1
        groups[a].append(dims)
        n += 1
        boundary += max(len(a), len(b)) > 1
        if set(a).isdisjoint(b):
            changed += 1
        elif len(a+b) > 2:
            ambiguous += 1
        corners = {chart(file, m+dm, h+dh) for dm, dh in product((-10, 10), repeat=2)}
        sensitive += len(set(''.join(corners))) > 1
    return dict(n=n, boundary_n=boundary, min_changed=changed, max_changed=changed+ambiguous,
                sensitive_n=sensitive, chart_to_shortcut=dict(sorted(counts.items())),
                regions={k: dict(n=len(groups[k]), span_mm=spans(groups[k])) for k in sorted(groups)})


def generate():
    files = {file: analyse(file, survey(file)) for file in fit_study.FILES}
    summary = {k: sum(row[k] for row in files.values())
               for k in ('n', 'boundary_n', 'min_changed', 'max_changed', 'sensitive_n')}
    if summary['n'] != 5428:
        raise ValueError('Sample changed')
    return dict(scope=PLAN['scope'], chart_pdf_sha256=PLAN['pdf_sha256'],
                survey_revision=fit_study.REVISION, summary=summary, files=files)


if __name__ == '__main__':
    (ROOT/'project/harness-chart.json').write_text(json.dumps(generate(), indent=2)+'\n',
                                                  encoding='utf-8', newline='\n')
