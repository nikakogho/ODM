"""Pair two leg surfaces with their bands on the pinned survey. Write aggregate counts only."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

from scripts import rig_coverage as coverage

rig = coverage.rig
RATIOS = ('1', '1.2', '1.3')
POSES = ('standing', 'closer', 'wider', 'step', 'fineStep')


def batch(records):
    dims = [{k: r[k] for k in rig.MM} for r in records]
    proc = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))], timeout=300,
                          text=True, input=json.dumps(dims, allow_nan=False), capture_output=True)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    rows = json.loads(proc.stdout)
    if len(rows) != len(records):
        raise ValueError('Incomplete survey batch')
    return rows


def labels(row):
    keys = {k for k, hit in row.items() if hit}
    if row['bands'] or row['left'] or row['right']:
        keys.add('anyBandIssue')
    if row['bands']:
        keys.add('both' if row['thighs'] else 'bandsOnly')
    if not row['thighs'] and 'anyBandIssue' in keys:
        keys.add('issueClearThighs')
    return keys


def counts(cases):
    return {key: sum(key in c for c in cases) for key in
            ('bands', 'thighs', 'both', 'bandsOnly', 'left', 'right', 'pelvis', 'oppositeLeg',
             'anyBandIssue', 'issueClearThighs')}


def changes(base, alt):
    return {k: dict(added=sum(k in b-a for a, b in zip(base, alt, strict=True)),
                    cleared=sum(k in a-b for a, b in zip(base, alt, strict=True)))
            for k in ('bands', 'thighs', 'anyBandIssue')}


def summarize(rows):
    if len(rows) < 30:
        raise ValueError('Small group')
    sets = {pose: {r: [labels(row[pose][r]) for row in rows] for r in RATIOS} for pose in POSES}
    out = dict(n=len(rows))
    for pose, group in sets.items():
        base = sets['step' if pose in ('step', 'fineStep') else 'standing']['1.2']
        table = out[pose] = {k: dict(**counts(v), vsDefault=changes(base, v)) for k, v in group.items()}
        table['allShapes'] = counts([set.intersection(*v) for v in zip(*group.values(), strict=True)])
    out['refinement'] = {r: changes(sets['step'][r], sets['fineStep'][r]) for r in RATIOS}
    out['eitherPose'] = {r: counts([a | b for a, b in zip(sets['standing'][r], sets['step'][r], strict=True)])
                         for r in RATIOS}
    return out


def report():
    records = rig.survey()
    if len(records) != 5428 or rig.report(records) != json.loads((rig.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Survey changed')
    with ThreadPoolExecutor(max_workers=5) as pool:
        groups = pool.map(batch, [records[i:i+183] for i in range(0, len(records), 183)])
        rows = [row for g in groups for row in g]
    result = summarize(rows)
    baseline = json.loads((rig.PROJECT/'combined.json').read_bytes())['survey']
    original = json.loads((rig.PROJECT/'leg-conflicts.json').read_bytes())['survey']
    for key, pose in [('standing', 'standing'), ('step', 'rightStep'), ('eitherPose', 'either')]:
        cell = result[key]['1.2']
        prev = baseline[pose]['issues']
        for new, old in [('bands', 'opposite'), ('left', 'L thigh band'), ('right', 'R thigh band')]:
            if cell[new] != prev.get(old, {}).get('total', 0):
                raise ValueError((pose, new, 'Changed band audit'))
        if key != 'eitherPose' and cell['thighs'] != original[pose]['thighs']:
            raise ValueError('Changed body intersections')
    by_mass = []
    for lo, hi in coverage.BANDS:
        selected = [r for p, r in zip(records, rows, strict=True) if lo <= p['mass'] <= hi]
        if len(selected) < 30:
            raise ValueError('Small group')
        by_mass.append(dict(minKg=lo/10, maxKgInclusive=hi/10, n=len(selected),
                            **{k: counts([labels(r[k]['1.2']) for r in selected]) for k in ('standing', 'step')}))
    high = [r for p, r in zip(records, rows, strict=True) if 1150 <= p['mass'] <= 1200]
    return dict(revision=rig.fit_study.REVISION, all=result, upper=summarize(high), byMass=by_mass)


if __name__ == '__main__':
    (rig.PROJECT/'thigh-shape.json').write_text(json.dumps(report(), indent=2, allow_nan=False)+'\n',
                                               encoding='utf-8', newline='\n')
