"""Compare turn only with partial and complete translation inferred from four panel endpoints."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import pack_tilt

ROOT = pack_tilt.ROOT
JS = Path(__file__).with_name('panel_follow.js')
run = pack_tilt.trials.run
prior = pack_tilt.trials.pack_rear.prior


def hashes():
    files = ('scripts/panel_follow.js','scripts/follow_trials.py')
    return {**pack_tilt.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    _,frames = run.frames()
    subset = [(c,i,q) for c,i,q in frames if i%12==0 or (c,i) in prior.run.TIMES]
    ids = [p['id'] for p in json.loads(run.original.PROFILES.read_bytes())['profiles']]
    if len(ids)!=13 or len(subset)!=667:
        raise ValueError('Selection changed')

    def batch(task):
        n,key = task
        payload = json.dumps(dict(n=n,id=key,frames=[q for _,_,q in subset]),allow_nan=False)
        result = subprocess.run(['node',str(JS)],input=payload,text=True,capture_output=True,
                                check=True,timeout=480)
        out = json.loads(result.stdout)
        if len(out)!=len(subset):
            raise ValueError('Incomplete batch')
        return out

    grids = {}
    for n in run.GRIDS:
        with ThreadPoolExecutor(max_workers=7) as pool:
            result = pool.map(batch,[(n,k) for k in ids])
            grids[str(n)] = [v for group in result for v in group]
    if before!=hashes():
        raise ValueError('Sources changed')
    return before,[(c,i) for c,i,_ in subset]*len(ids),grids


def survey():
    before = hashes()
    source = prior.rise.run.height_trials.order_run
    tasks = [{k:r[k] for k in source.source.rig.MM} for r in source.source.survey()]
    if len(tasks)!=5428:
        raise ValueError('Missing survey records')
    frames = {**prior.run.inputs(),'left-bent':'left-bent','step':'right-step','standing':'standing'}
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
