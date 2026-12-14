"""Screen lower-front alternatives on dimension-only survey records, releasing paired totals."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import current_survey as survey

JS = Path(__file__).with_suffix('.js')
KEYS = ('base', 'medium', 'one', 'half', 'two')


def hashes():
    names = ['scripts/front_survey.py', 'scripts/front_survey.js', 'scripts/shoulder_front.js',
             'scripts/shoulder_shape.js', 'desk/shoulder-front.js', 'project/current-survey.json']
    return {**survey.hashes(), **{name: sha256((survey.ROOT/name).read_bytes()).hexdigest() for name in names}}


def batch(group):
    payload = [{k: r[k] for k in survey.coverage.rig.MM} for r in group]
    task = subprocess.run(['node', str(JS)], text=True, input=json.dumps(payload, allow_nan=False),
                          capture_output=True, timeout=240, check=True)
    cases = json.loads(task.stdout)
    if len(cases) != len(group):
        raise ValueError('Dropped rows')
    return cases


def summarize(rows, poses, prior):
    def cases(k):
        return [set(v for p in poses for v in r[p][k]) for r in rows]
    base = cases('base')
    out = dict(n=len(rows))
    if len(rows) != prior['n']:
        raise ValueError('Changed survey size')
    for key in KEYS:
        current = cases(key)
        changes = survey.pairs(base, current)
        added = [b-a for a, b in zip(base, current, strict=True)]
        out[key] = dict(**survey.combined.paired(list(map(bool, base)), list(map(bool, current))),
                        addedPair=sum(map(bool, added)), pairs=changes,
                        headOrNeck=sum(any(s.endswith((' / Head', ' / Neck')) for s in x) for x in current),
                        newHeadOrNeck=sum(any(s.endswith((' / Head', ' / Neck')) for s in x) for x in added))
    expected = {k: v for k, v in prior['bodyPairs'].items() if ' yoke / ' in k}
    if out['medium']['pairs'] != expected:
        raise ValueError('Changed named survey contacts')
    return out


def report():
    before = hashes()
    prior = json.loads((survey.PROJECT/'current-survey.json').read_bytes())
    rig = survey.coverage.rig
    records = rig.survey()
    if rig.report(records) != json.loads((survey.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey profiles')
    result = dict(sources=before, revision=rig.fit_study.REVISION)
    if prior['revision'] != result['revision']:
        raise ValueError('Changed survey')
    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = [records[i:i+320] for i in range(0, len(records), 320)]
        results = [r for group in pool.map(batch, groups) for r in group]
    for n in map(str, survey.GRIDS):
        rows = [r[n] for r in results]
        table = result[n] = {p: summarize(rows, (p,), prior[n][p]) for p in survey.POSES}
        table['either'] = summarize(rows, survey.POSES, prior[n]['either'])
    if before != hashes():
        raise ValueError('Changed study inputs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    payload = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(payload, indent=2, allow_nan=False), file=dest)
