"""Unoccupied torso and harness intersection replay on both meshes and both motion clips."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scripts import cargo_layout as study

OUTPUT = 'project/cargo-replay.json'
ROOT,trials = study.ROOT,study.trials
SETS = ['selection','sampled']


def sources():
    return {**study.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in [study.OUTPUT,'scripts/cargo_replay.py']}}


def inputs():
    d = study.read(study.OUTPUT)
    if study.hashes()!=d['sources']:
        raise ValueError('Changed selection')
    return {stage+'-'+mode:d[stage]['layouts'][mode]['items']
            for stage in SETS for mode in study.MODES}


def run():
    before,layouts = sources(),inputs()
    _,raw = trials.frame_trials.frames()
    tasks = [(p,n,batch) for p in study.IDS for n in study.MESH
             for batch in [None]+[raw[i:i+660] for i in range(0,len(raw),660)]]
    records = {k:{} for k in layouts}

    def check(task):
        p,n,batch = task
        frames = [q for _,_,q in batch] if batch else None
        results = trials.check(dict(id=p,n=n,frames=frames,layouts=list(layouts.values()),
                                    direct=not batch))
        keys = [(c,i) for c,i,q in batch] if batch else [('poses',i) for i in range(17)]
        return p,n,keys,results

    with ThreadPoolExecutor(max_workers=10) as pool:
        for p,n,keys,results in pool.map(check,tasks):
            for (clip,i),hits in zip(keys,results,strict=True):
                for name,items in zip(layouts,hits,strict=True):
                    records[name].setdefault((p,clip,i),{})[n] = set(map(tuple,items))
    summaries = {}
    for key,rows in records.items():
        if len(rows)!=3*7927 or any(sorted(v)!=study.MESH for v in rows.values()):
            raise ValueError('Incomplete drawings')
        out = summaries[key] = {}
        for group in ('poses','sample','held'):
            selected = {j:h for j,h in rows.items()
                        if ('poses' if j[1]=='poses' else 'sample' if j[2]%12==0 else 'held')==group}
            both = {j:set.union(*v.values()) for j,v in selected.items()}
            out[group] = dict(**trials.summary(both),
                perMesh=[sum(bool(v[n]) for v in selected.values()) for n in study.MESH],
                perShape=[sum(bool(v) for j,v in both.items() if j[0]==p) for p in study.IDS])
        print(key,[v['overlap'] for v in out.values()],flush=True)
    if before!=sources():
        raise ValueError('Changed replay')
    return dict(sources=before,results=summaries)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    report = run()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(report,indent=2,allow_nan=False),file=stream)
