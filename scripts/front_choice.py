"""Freeze the shoulder selection on the coarser standing drawing, then rescore only changed builds."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import front_coverage as coverage
from scripts import current_survey as survey

JS = Path(__file__).with_suffix('.js')


def hashes():
    names = ['scripts/front_choice.py', 'scripts/front_choice.js', 'scripts/front_coverage.py']
    return {**coverage.hashes(), **{n: sha256((survey.ROOT/n).read_bytes()).hexdigest() for n in names}}


def batch(records):
    profiles = [{k: r[k] for k in survey.coverage.rig.MM} for r in records]
    proc = subprocess.run(['node', str(JS)], input=json.dumps(profiles, allow_nan=False), text=True,
                          capture_output=True, timeout=240, check=True)
    scores = json.loads(proc.stdout)
    if len(scores) != len(records):
        raise ValueError('Incomplete score batch')
    return scores


def changes(rows):
    return dict(added=sum(r['after'] and not r['before'] for r in rows),
                cleared=sum(r['before'] and not r['after'] for r in rows),
                newGear=sum(r['gear'] for r in rows),
                addedPairs=dict(sorted(Counter(v for r in rows for v in r['regained']).items())),
                removedPairs=dict(sorted(Counter(v for r in rows for v in r['removed']).items())))


def report():
    before = hashes()
    prior = json.loads((survey.PROJECT/'current-survey.json').read_bytes())
    screen = json.loads((survey.PROJECT/'front-survey.json').read_bytes())
    rig = survey.coverage.rig
    records = rig.survey()
    if rig.report(records) != json.loads((survey.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed profiles')
    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = [records[i:i+300] for i in range(0, len(records), 300)]
        rows = [r for group in pool.map(batch, groups) for r in group]
    changed = [r for r in rows if r['pick'] == 'two']
    out = dict(sources=before, n=len(rows), switched=len(changed), selectedGrid=28)
    for n in map(str, survey.GRIDS):
        result = out[n] = {}
        for k in ('medium', 'two'):
            total = sum(r['standingChecks'][n][k] for r in rows)
            if total != screen[n]['standing'][k]['headOrNeck']:
                raise ValueError('Changed standing control')
            result[k] = total
        result['selected'] = sum(r['standingChecks'][n][r['pick']] for r in rows)
        result['wouldSwitch'] = sum(r['standingChecks'][n]['medium'] and
                                    not r['standingChecks'][n]['two'] for r in rows)
        result['changedChoice'] = sum((r['pick'] == 'two') != (r['standingChecks'][n]['medium'] and
                                      not r['standingChecks'][n]['two']) for r in rows)
        delta = changes([v for r in changed for k, v in r[n].items() if k != 'stand'])
        result['moving'] = dict(n=16*len(rows), **delta)
        poses = {'standing': ['stand'], 'rightStep': ['right-step'], 'either': ['stand','right-step']}
        for key, ids in poses.items():
            group = [{'before': any(r[n][p]['before'] for p in ids),
                      'after': any(r[n][p]['after'] for p in ids)} for r in changed]
            add = sum(r['after'] and not r['before'] for r in group)
            clear = sum(r['before'] and not r['after'] for r in group)
            old = prior[n][key]['current']['harness']
            result[key] = dict(medium=old, selected=old+add-clear, added=add, cleared=clear)
    if hashes() != before:
        raise ValueError('Changed study files')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh path')
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(data, indent=2, allow_nan=False), file=dest)
