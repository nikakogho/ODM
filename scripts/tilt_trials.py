"""Rigid displacement sensitivity for both motion models, on survey and complete drawings."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import pack_rear

ROOT = pack_rear.ROOT
JS = Path(__file__).with_name('tilt_trials.js')
run = pack_rear.motion.run


def hashes():
    files = ('scripts/box_shift.js','scripts/tilt_trials.py','scripts/tilt_trials.js','project/pack-rear.json')
    return {**pack_rear.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def survey():
    before = hashes()
    source = pack_rear.rise.run.height_trials.order_run
    tasks = [{k:r[k] for k in source.source.rig.MM} for r in source.source.survey()]
    if len(tasks)!=5428:
        raise ValueError('Missing survey records')
    frames = {**pack_rear.prior.run.inputs(),'left-bent':'left-bent','step':'right-step','standing':'standing'}
    grids = {}
    for n in (28,56):
        result = source.batch(tasks,n,JS,frames=list(frames.values()))
        if len(result)!=len(tasks) or any(len(row)!=len(frames) for row in result):
            raise ValueError('Incomplete survey')
        grids[str(n)] = {k:[r[j] for r in result] for j,k in enumerate(frames)}
        print('Survey',n,flush=True)
    if before!=hashes():
        raise ValueError('Inputs changed')
    return before,grids


def replay():
    before = hashes()
    _,frames = run.frames()
    ids = [p['id'] for p in json.loads(run.original.PROFILES.read_bytes())['profiles']]
    if len(ids)!=13 or len(frames)!=7910:
        raise ValueError('Selection changed')

    def batch(task):
        n,key,start = task
        subset = [v for _,_,v in frames[start:start+1200]]
        payload = json.dumps(dict(n=n,id=key,frames=subset),allow_nan=False)
        result = subprocess.run(['node',str(JS)],input=payload,text=True,capture_output=True,
                                check=True,timeout=480)
        out = json.loads(result.stdout)
        if len(out)!=len(subset):
            raise ValueError('Incomplete batch')
        return out

    grids = {}
    for n in run.GRIDS:
        tasks = [(n,k,i) for i in range(0,len(frames),1200) for k in ids]
        by_id = {k:[] for k in ids}
        with ThreadPoolExecutor(max_workers=13) as pool:
            for (_,k,_),rows in zip(tasks,pool.map(batch,tasks),strict=True):
                by_id[k].extend(rows)
        grids[str(n)] = [row for k in ids for row in by_id[k]]
        print('Motion',n,flush=True)
    if before!=hashes():
        raise ValueError('Sources changed')
    return before,grids
