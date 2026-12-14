"""Do simulated straight climbs ask the upper drawing to change as much as the pose set?"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import frame_fit as frame, lower_ascent as ascent, fixed_targets as study

ROOT,read,require = frame.ROOT,frame.READ,frame.require
OUTPUT = 'project/ascent-panels.json'
JS = 'scripts/ascent_panels.js'


def sources():
    result = {}
    for source in (frame,ascent,study):
        data = read(source.OUTPUT)
        require(data['sources']==source.sources(),'Recheck '+source.OUTPUT)
        result.update(data['sources'])
        result[source.OUTPUT] = sha256((ROOT/source.OUTPUT).read_bytes()).hexdigest()
    for path in (JS,'scripts/ascent_panels.py'):
        result[path] = sha256((ROOT/path).read_bytes()).hexdigest()
    return result


def inputs(folder):
    cases = []
    with frame.replay.inputs() as dirs:
        for pair in sorted(read(ascent.OUTPUT)['pairs'],key=lambda r:r['kg']):
            r, = [v for v in pair['runs'] if v['dt']==.00025]
            cfg = ascent.hold.config(dirs['reference'],r['kg'],r['dt'])
            c = frame.project(folder,r,cfg)
            frames = np.array([v['upper'] for v in c['frames']])
            np.testing.assert_allclose(frames@frames.transpose(0,2,1),np.broadcast_to(np.eye(3),frames.shape),atol=1e-10)
            np.testing.assert_allclose(np.linalg.det(frames),1,rtol=0,atol=1e-10)
            angles = np.degrees(np.arccos(np.clip(frames[:,1,1],-1,1)))
            cases.append(dict(kg=r['kg'],count=len(frames),degrees=[angles.min(),angles.max()],frames=frames.tolist()))
    require([v['kg'] for v in cases]==[60,90,120],'Missing trial')
    return cases


def summary(rows):
    require(all(0<=v['local']<=v['family']+1e-8 and v['family']<=v['standingChoice']+1e-8 for v in rows),
            'Violated lower bound')
    return {k:study.menu.stats([v[k] for v in rows]) for k in ('standingChoice','family','local')}


def report(folder):
    identity = sources()
    cases = inputs(folder)
    data = json.dumps(dict(cases=cases),allow_nan=False)
    def work(i):
        return json.loads(subprocess.check_output(['node',JS,str(i),'5'],input=data,text=True,cwd=ROOT))
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = sorted([v for chunk in pool.map(work,range(5)) for v in chunk],key=lambda r:r['id'])
    require(len(rows)==len({r['id'] for r in rows})==13,'Missing drawings')
    for i,c in enumerate(cases):
        del c['frames']
        for key in ('ascent','withStanding'):
            group = [r['runs'][i][key] for r in rows]
            c[key] = summary(group)
            c[key]['smallerLocal'] = sum(v['local']<r['control']['local']-1e-8 for v,r in zip(group,rows,strict=True))
    require(sources()==identity,'Changed sources')
    return dict(sources=identity,control=summary([r['control'] for r in rows]),cases=cases,drawings=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report(args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
