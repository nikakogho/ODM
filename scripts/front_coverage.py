"""Pair whole-harness flags for shoulder alternatives on the survey, without exporting individual records."""
from concurrent.futures import ThreadPoolExecutor
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import current_survey as survey, front_survey as front

JS = Path(__file__).with_name('front_joint.js')


def hashes():
    names = ['scripts/front_joint.js', 'scripts/front_coverage.py', 'project/front-survey.json']
    return {**front.hashes(), **{name: sha256((survey.ROOT/name).read_bytes()).hexdigest() for name in names}}


def batch(job):
    n, group = job
    payload = dict(n=n, profiles=[{k: r[k] for k in survey.coverage.rig.MM} for r in group])
    task = subprocess.run(['node', str(JS), 'survey'], text=True, input=json.dumps(payload, allow_nan=False),
                          capture_output=True, timeout=330, check=True)
    rows = json.loads(task.stdout)
    if len(rows) != len(group):
        raise ValueError('Incomplete survey batch')
    return rows


def summary(rows, poses):
    if len(rows) < 30:
        raise ValueError('Small group')
    out = dict(n=len(rows))

    def flags(k, flag):
        return [any(bool(r[p][k][flag]) for p in poses) for r in rows]
    for key in front.KEYS:
        out[key] = {flag: survey.combined.paired(flags('medium', flag), flags(key, flag))
                    for flag in ('harness', 'gear', 'fold', 'other', 'contacts', 'adjacent')}
    return out


def report():
    before = hashes()
    prior = json.loads((survey.PROJECT/'current-survey.json').read_bytes())
    strips = json.loads((survey.PROJECT/'front-survey.json').read_bytes())
    rig = survey.coverage.rig
    records = rig.survey()
    if rig.report(records) != json.loads((survey.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Profile summaries changed')
    result = dict(sources=before, revision=rig.fit_study.REVISION)
    if result['revision'] != prior['revision']:
        raise ValueError('Changed survey inputs')
    with ThreadPoolExecutor(max_workers=4) as pool:
        for n in map(str, survey.GRIDS):
            jobs = [(int(n), records[i:i+240]) for i in range(0, len(records), 240)]
            rows = [r for group in pool.map(batch, jobs) for r in group]
            table = result[n] = {p: summary(rows, (p,)) for p in survey.POSES}
            table['either'] = summary(rows, survey.POSES)
            for pose, group in table.items():
                for flag in ('harness', 'gear'):
                    if group['medium'][flag]['total'] != prior[n][pose]['current'][flag]:
                        raise ValueError('Changed control '+flag)
                for key in front.KEYS:
                    if group[key]['contacts']['total'] != strips[n][pose][key]['total']:
                        raise ValueError('Changed shoulder contact count')
            table['byMass'] = []
            for (lo, hi), old in zip(survey.coverage.BANDS, prior[n]['byMass'], strict=True):
                group = [r for rec, r in zip(records, rows, strict=True) if lo <= rec['mass'] <= hi]
                row = summary(group, survey.POSES)
                if row['n'] != old['n'] or row['medium']['harness']['total'] != old['current']['harness']:
                    raise ValueError('Changed mass group')
                table['byMass'].append(dict(minKg=lo/10, maxKgInclusive=hi/10, n=row['n'],
                                            **{k: row[k]['harness'] for k in front.KEYS}))
    if before != hashes():
        raise ValueError('Study inputs changed')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new path')
    data = report()
    with args.output.open('x', encoding='utf-8', newline='\n') as dest:
        print(json.dumps(data, indent=2, allow_nan=False), file=dest)
