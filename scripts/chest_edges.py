"""Locate arm crossings with the original mesh connectivity intact."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
from scripts import rig_profiles as rig, rig_replay as replay

PROJECT = rig.PROJECT


def worker(payload):
    proc = subprocess.run(['node',str(Path(__file__).with_suffix('.js'))],
                          input=json.dumps(payload,allow_nan=False),text=True,capture_output=True,timeout=300)
    if proc.returncode:
        raise ValueError(proc.stderr[:500])
    return json.loads(proc.stdout)


def sums(rows):
    if isinstance(rows[0],bool):
        return sum(rows)
    return {k:sums([r[k] for r in rows]) for k in rows[0]}


def report():
    records = rig.survey()
    if rig.report(records)!=json.loads((PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    dims = [{k:r[k] for k in rig.MM} for r in records]
    _, samples = replay.sample()
    poses = [s[2] for s in samples]
    data = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for key,rows,step in [('survey',dims,300),('poses',poses,24)]:
            jobs = [{key:rows[i:i+step]} for i in range(0,len(rows),step)]
            cases = [case for group in pool.map(worker,jobs) for case in group]
            data[key] = dict(n=len(cases),**sums(cases))
    ref = json.loads((PROJECT/'arm-sections.json').read_bytes())['cells']['original']['original']
    motion = json.loads((PROJECT/'chest-motion.json').read_bytes())['sampled']['chest']
    for k,n,a,b in [('survey',5428,ref['hits'],ref['tapered']),
                    ('poses',8606,motion['original'],motion['tapered'])]:
        item = data[k]
        if (item['n'],item['original']['hit'],item['tapered']['hit'])!=(n,a,b):
            raise ValueError('Changed baseline')
    return data


if __name__=='__main__':
    (PROJECT/'chest-edges.json').write_text(json.dumps(report(),indent=2)+'\n',encoding='utf-8',newline='\n')
