"""Test the current full-body viewer against Lower bands at standing and right step."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import combined, rig_coverage as coverage

ROOT = coverage.ROOT
PROJECT = ROOT / 'project'
JS = Path(__file__).with_suffix('.js')
POSES = ('standing', 'rightStep')
GRIDS = (28, 56)


def hashes():
    names = ['desk/belt-curve.js', 'desk/waist-rims.js', 'desk/shoulder-shape.js', 'desk/fixed.js',
             'desk/carried.js', 'scripts/combined.py', 'scripts/rig_coverage.py', 'scripts/belt_map.js',
             'scripts/shoulder_map.js', 'scripts/current_survey.py', 'scripts/current_survey.js',
             'scripts/fit_study.py', 'scripts/fit_forms.py', 'project/belt-joint.json', 'project/combined.json']
    return {**coverage.hashes(), **{name: sha256((ROOT/name).read_bytes()).hexdigest() for name in names}}


def batch(inputs):
    n, group = inputs
    payload = dict(n=n, profiles=[{k: r[k] for k in coverage.rig.MM} for r in group])
    task = subprocess.run(['node', str(JS)], text=True, input=json.dumps(payload, allow_nan=False),
                          capture_output=True, timeout=360)
    if task.returncode:
        raise RuntimeError(task.stderr[:500])
    scores = json.loads(task.stdout)
    if len(scores) != len(group):
        raise ValueError('Missing drawings')
    return scores


def pairs(before, after):
    keys = sorted(set().union(*before, *after))
    return {k: combined.paired([k in s for s in before], [k in s for s in after]) for k in keys}


def summarize(rows, poses, detail=True):
    # Use the earlier survey reducer with lower bands as the control and the new drawing as the candidate.
    renamed = [{p: dict(original=r[p]['lower'], combined=r[p]['next']) for p in poses} for r in rows]
    out = combined.survey_summary(renamed, poses, detail)
    out['lower'] = out.pop('original')
    out['current'] = out.pop('combined')
    if detail:
        def collect(key):
            return [set(v for p in poses for v in r[p][key]) for r in rows]
        out['bodyPairs'] = pairs(*[[set(v for p in poses for v in r[p][layout]['pairs']) for r in rows]
                                   for layout in ('lower', 'next')])
        out['beltOnly'] = pairs(collect('levelHits'), collect('curveHits'))
        out['panelBelt'] = sum(map(bool, collect('panelBelt')))
    return out


def verify(row, prior):
    if row['n'] != prior['n'] or row['lower'] != prior['combined']:
        raise ValueError('Lower bands baseline changed')
    if 'issues' in row:
        for key in set(row['issues']) | set(prior['issues']):
            item = row['issues'].get(key, dict(total=0, added=0, cleared=0))
            if item['total'] + item['cleared'] - item['added'] != prior['issues'].get(key, {}).get('total', 0):
                raise ValueError('Changed baseline part '+key)


def report():
    before = hashes()
    prior = json.loads((PROJECT/'combined.json').read_bytes())['survey']
    records = coverage.rig.survey()
    if coverage.rig.report(records) != json.loads((PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Survey medians changed')
    result = dict(sources=before, revision=coverage.rig.fit_study.REVISION)
    if result['revision'] != prior['revision']:
        raise ValueError('Previous survey revision differs')
    with ThreadPoolExecutor(max_workers=4) as pool:
        for n in GRIDS:
            batches = [(n, records[i:i+320]) for i in range(0, len(records), 320)]
            rows = [r for batch_rows in pool.map(batch, batches) for r in batch_rows]
            table = result[str(n)] = {p: summarize(rows, (p,)) for p in POSES}
            table['either'] = summarize(rows, POSES)
            if n == 28:
                for key in table:
                    verify(table[key], prior[key])
            table['byMass'] = []
            for (lo, hi), old in zip(coverage.BANDS, prior['byMass'], strict=True):
                subset = [r for rec, r in zip(records, rows, strict=True) if lo <= rec['mass'] <= hi]
                group = summarize(subset, POSES, False)
                if n == 28:
                    verify(group, old)
                table['byMass'].append(dict(minKg=lo/10, maxKgInclusive=hi/10, **group))
            if sum(r['n'] for r in table['byMass']) != len(records):
                raise ValueError('Incomplete mass groups')
    if before != hashes():
        raise ValueError('Changed survey inputs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh destination')
    payload = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(payload, indent=2, allow_nan=False), file=dest)
