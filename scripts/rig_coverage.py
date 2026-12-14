"""Audit closer shoulder strips on paired survey dimensions, with no row exports."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess

from scripts import rig_profiles as rig

ROOT = rig.PROJECT.parent
JS = Path(__file__).with_suffix('.js')
FLAGS = ('body', 'fold', 'overlap', 'band', 'bandFold', 'opposite', 'degenerate', 'any')
BANDS = ((600, 649), (650, 749), (750, 849), (850, 949), (950, 1049),
         (1050, 1149), (1150, 1200))


def hashes():
    names = ['desk/rig-model.js', 'desk/rig-panels.js', 'desk/rig-bands.js', 'scripts/rig_bands.js',
             'scripts/rig_audit.js', 'scripts/rig_coverage.js', 'scripts/rig_profiles.py',
             'project/rig-profiles.json', 'project/rig-poses.json']
    return {name: sha256((ROOT/name).read_bytes()).hexdigest() for name in names}


def batch(rows):
    cases = [{k: r[k] for k in rig.MM} for r in rows]
    run = subprocess.run(['node', str(JS)], text=True, capture_output=True, timeout=300,
                         input=json.dumps(cases, allow_nan=False))
    if run.returncode:
        raise RuntimeError(run.stderr[:500])
    pairs = json.loads(run.stdout)
    if len(pairs) != len(rows):
        raise ValueError('Missing scored cases')
    return pairs


def distribution(values):
    return dict(median=round(median(values), 5), p95=round(rig.body_sizes.percentile(values, 95), 5),
                max=round(max(values), 5))


def phase(rows):
    for r in rows:
        if r['flags']['any'] != any(r['flags'][k] for k in FLAGS[:-1]):
            raise ValueError('Union mismatch')
    return dict(counts={k: sum(r['flags'][k] for r in rows) for k in FLAGS},
                parts=dict(sorted(Counter(hit for r in rows for hit in r['hits']).items())),
                edges={k: distribution([r[k] for r in rows]) for k in ('growth', 'shortening')},
                maxDrift=round(max(r['drift'] for r in rows), 5))


def summarize(rows):
    if len(rows) < 30:
        raise ValueError('Group too small')
    a = [r['standing'] for r in rows]
    b = [r['rightStep'] for r in rows]
    counts = Counter((x['flags']['any'], y['flags']['any']) for x, y in zip(a, b, strict=True))
    return dict(n=len(rows), standing=phase(a), rightStep=phase(b),
                paired=dict(standingOnly=counts[True, False], stepOnly=counts[False, True],
                            both=counts[True, True], neither=counts[False, False],
                            either=len(rows)-counts[False, False]))


def report():
    before = hashes()
    rows = rig.survey()
    if rig.report(rows) != json.loads((rig.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Original subgroup medians did not reproduce')
    width = (len(rows)+2)//3
    with ThreadPoolExecutor(max_workers=3) as pool:
        chunks = pool.map(batch, [rows[i:i+width] for i in range(0, len(rows), width)])
        scores = [r for chunk in chunks for r in chunk]
    if before != hashes():
        raise ValueError('Source changed during coverage run')
    matched = [dict(mass=r['mass'], stature=r['stature'], **s)
               for r, s in zip(rows, scores, strict=True)]
    by_mass = [dict(minKg=lo/10, maxKgInclusive=hi/10,
                    **summarize([r for r in matched if lo <= r['mass'] <= hi])) for lo, hi in BANDS]
    if sum(group['n'] for group in by_mass) != len(rows):
        raise ValueError('Mass bands did not partition the survey')
    typical = dict(middleHeight=summarize(rig.body_sizes.slice_by(matched, 'stature', 40, 60)),
                   near80=summarize([r for r in matched if 790 <= r['mass'] <= 810]))
    return dict(scope='Synthetic drawing checks only. All masses refer to people, not equipment.',
                sample_n=len(rows), survey_revision=rig.fit_study.REVISION, hashes=before,
                poses=['stand', 'right-step'], direction=-1, overall=summarize(matched),
                byMass=by_mass, typical=typical)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    dest = parser.parse_args().output
    if dest.exists():
        parser.error('Fresh output required')
    result = json.dumps(report(), allow_nan=False, indent=2)
    with dest.open('x', encoding='utf-8', newline='\n') as f:
        print(result, file=f)
