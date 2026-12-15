"""Recheck hand poses lost to the wall when moving from quarter to full support."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scripts import nine_levels as levels

b,require,d = levels.b,levels.require,levels.d
JS = 'scripts/nine_targets.js'
OUTPUT = 'project/nine-targets.json'


def sources():
    pin = levels.sources()
    require(b.read(levels.OUTPUT)['sources']==pin,'Stale stances')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (levels.OUTPUT,JS,'scripts/nine_targets.py')}}


def worker(job):
    return json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,timeout=180,
        input=json.dumps(job,allow_nan=False,separators=(',',':')).encode()))


def summarize(rows,labels):
    out = []
    for mode in range(4):
        cases = [c for row in rows for c in row['records'] if c['mode']==mode and c['label'] in labels]
        arms = [a for c in cases for a in c['arms']]
        counts = {k:sum(c['status']==k for c in cases) for k in ('outOfRange','wall','support','clear')}
        require(sum(counts.values())==len(cases),'Missing result')
        out.append(dict(**counts,total=len(cases),arms=len(arms),
                        maxMissMm=max(a['miss'] for a in arms),
                        maxElbowMm=max((a['elbowMm'] or 0) for a in arms)))
    return out


def report(folder):
    pin = sources()
    prior = b.read(levels.OUTPUT)
    ends = np.array(d.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'])
    jobs = []
    for case,req,ctrl in zip(d.prepare(),levels.r.requests(folder),prior['rows'],strict=True):
        routes,checks = levels.stances(case,req,ends)
        require(checks==ctrl['checks'] and (ctrl['shape'],ctrl['kg'])==(case[0],case[1].kg),'Changed case')
        jobs.append(dict(payload=req['payload'],routes=routes,control=ctrl,limit=levels.LIMIT))
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(worker,jobs))
    groups = levels.r.inputs.study.GROUPS
    totals = {name:summarize(rows,labels) for name,labels in
              dict(groups,combined=groups['first']+groups['second']).items()}
    for name,values in totals.items():
        for v,ref in zip(values,prior['totals'][name],strict=True):
            require(v['total']==ref['levels'][-1]['wall']-ref['levels'][1]['wall'],'Changed nested sample')
    require(sources()==pin,'Changed files')
    return dict(sources=pin,rows=rows,totals=totals,physicalFit=None,loadedMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
