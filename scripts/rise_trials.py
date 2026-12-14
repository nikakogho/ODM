"""Compute allowable translations for comparison on each fixed drawing."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import frame_trials, height_trials, pack_offset

ROOT = frame_trials.ROOT
JS = Path(__file__).with_name('rise_windows.js')
SURVEY = ('standing','step','left-bent')


def hashes():
    files = ('scripts/rise_trials.py','scripts/rise_windows.js','project/pack-offset.json')
    return {**pack_offset.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    source = height_trials.source
    people = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
    _,frames = frame_trials.frames()
    ids = [p['id'] for p in json.loads(frame_trials.original.PROFILES.read_bytes())['profiles']]
    if len(ids)!=13 or len(people)!=5428 or len(frames)!=7910:
        raise ValueError('Selection changed')

    def batch(task):
        n,key,start = task
        subset = [v for _,_,v in frames[start:start+1600]]
        payload = json.dumps(dict(n=n,id=key,frames=subset),allow_nan=False)
        result = subprocess.run(['node',str(JS)],input=payload,text=True,capture_output=True,
                                check=True,timeout=480)
        out = json.loads(result.stdout)
        if len(out)!=len(subset):
            raise ValueError('Incomplete batch')
        return out

    grids = {}
    for n in frame_trials.GRIDS:
        survey = height_trials.order_run.batch(people,n,JS)
        if len(survey)!=len(people) or any(len(group)!=3 for group in survey):
            raise ValueError('Incomplete survey')
        group = grids[str(n)] = {pose:[v[i] for v in survey] for i,pose in enumerate(SURVEY)}
        print('Survey',n,flush=True)
        tasks = [(n,k,i) for i in range(0,len(frames),1600) for k in ids]
        by_id = {k:[] for k in ids}
        with ThreadPoolExecutor(max_workers=13) as pool:
            for (_,k,_),rows in zip(tasks,pool.map(batch,tasks),strict=True):
                by_id[k].extend(rows)
        group['recorded'] = [row for k in ids for row in by_id[k]]
        print('Motion',n,flush=True)
    if before!=hashes():
        raise ValueError('Sources changed')
    return before,[(c,i) for c,i,_ in frames],grids
