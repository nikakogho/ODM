"""Identify the surfaces crossed by the standing chest band in the paired survey."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess

from scripts import rig_profiles as rig


def batch(rows):
    payload = [{k:r[k] for k in rig.MM} for r in rows]
    proc = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))], timeout=300,
                          text=True, input=json.dumps(payload,allow_nan=False), capture_output=True)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    return json.loads(proc.stdout)


def combine(parts):
    if isinstance(parts[0],int):
        return sum(parts)
    return {k:combine([p[k] for p in parts if k in p]) for k in sorted(set().union(*parts))}


def report():
    records = rig.survey()
    if len(records)!=5428 or rig.report(records)!=json.loads((rig.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey summaries')
    with ThreadPoolExecutor(max_workers=4) as pool:
        result = combine(list(pool.map(batch,[records[i::4] for i in range(4)])))
    old = json.loads((rig.PROJECT/'rig-coverage.json').read_bytes())['overall']
    if result['n']!=old['n'] or result['any']['original']!=old['standing']['parts']['Chest']:
        raise ValueError('Standing reference changed')
    return dict(surveyRevision=rig.fit_study.REVISION, **result)


if __name__=='__main__':
    (rig.PROJECT/'chest-survey.json').write_text(json.dumps(report(),indent=2)+'\n',
                                                encoding='utf-8',newline='\n')
