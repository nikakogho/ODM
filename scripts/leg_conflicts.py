"""Compare thigh band and body crossings. Keep survey rows off disk."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess

from scripts import rig_profiles as rig
ROOT = rig.PROJECT.parent


def worker(payload):
    proc = subprocess.run(['node',str(Path(__file__).with_suffix('.js'))],
                          text=True,input=json.dumps(payload,allow_nan=False),
                          capture_output=True,timeout=360)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    return json.loads(proc.stdout)


def merge(parts):
    if isinstance(parts[0],int):
        return sum(parts)
    return {k:merge([p.get(k,0) for p in parts]) for k in sorted(set().union(*parts))}


def report():
    records = rig.survey()
    if len(records)!=5428 or rig.report(records)!=json.loads((rig.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey summaries')
    rows = [{k:r[k] for k in rig.MM} for r in records]
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts = list(pool.map(worker,[dict(rows=rows[i::4]) for i in range(4)]))
    result = merge(parts)
    old = json.loads((rig.PROJECT/'rig-coverage.json').read_bytes())['overall']
    for pose in ('standing','rightStep'):
        entry = result[pose]
        if entry['n']!=old['n'] or entry['bands']!=old[pose]['counts']['opposite']:
            raise ValueError('Earlier band pair counts changed')
        for side in ('left','right'):
            if entry[side]['total']!=old[pose]['parts'].get(side[0].upper()+' thigh band',0):
                raise ValueError('Earlier band versus body counts changed')
    return dict(surveyRevision=rig.fit_study.REVISION,survey=result,
                examples=worker(dict(examples=True)))


if __name__=='__main__':
    (rig.PROJECT/'leg-conflicts.json').write_text(json.dumps(report(),indent=2)+'\n',
                                                  encoding='utf-8',newline='\n')
