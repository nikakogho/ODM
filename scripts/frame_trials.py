"""Replay all complete frames on both meshes, preserving the earlier sampling clock."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from scripts import pack_height, fixed_between as original

ROOT, JS = original.ROOT, Path(__file__).with_name('pack_frames.js')
GRIDS = (28,56)


def hashes():
    files = ('scripts/pack_frames.js','scripts/frame_trials.py','scripts/fixed_between.py','project/pack-height.json')
    return {**pack_height.hashes(),**original.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def frames():
    library = json.loads(original.replay.POSES.read_bytes())
    if library['hashes']!=original.rig.source.PLAN['files'] or original.replay.STRIDE!=12:
        raise ValueError('Changed motion sources')
    rows,counts = [],{}
    for clip in library['hashes']:
        raw = original.rig.source.load(clip,original.rig.LABELS)
        _,_,counts[clip] = original.complement(raw)
        points,check = original.rig.project(raw)
        if check!=library['counts'][clip]:
            raise ValueError('Changed selection')
        features,_ = original.rig.features(points)
        valid = original.np.logical_and.reduce([original.np.isfinite(raw[k]).all(axis=1)
                                               for k in original.rig.LABELS])
        rows.extend((clip,int(i),original.replay.pose(v))
                    for i,v in zip(original.np.flatnonzero(valid),features,strict=True))
    _,prior = original.replay.sample()
    if len(rows)!=7910 or len(prior)!=662 or [(c,q) for c,i,q in rows if i%12==0]!=[(c,q) for c,_,q in prior]:
        raise ValueError('Changed subset')
    return counts,rows


def compute():
    before = hashes()
    ids = [p['id'] for p in json.loads(original.PROFILES.read_bytes())['profiles']]
    counts,rows = frames()
    def batch(task):
        n,key,start = task
        subset = [v for _,_,v in rows[start:start+2000]]
        payload = json.dumps(dict(n=n,id=key,frames=subset),allow_nan=False)
        result = subprocess.run(['node',str(JS)],input=payload,text=True,capture_output=True,
                                check=True,timeout=480)
        out = json.loads(result.stdout)
        if len(out)!=len(subset):
            raise ValueError('Incomplete batch')
        return out

    grids = {}
    with ThreadPoolExecutor(max_workers=13) as pool:
        for n in GRIDS:
            tasks = [(n,key,i) for i in range(0,len(rows),2000) for key in ids]
            grid = grids[str(n)] = {key:[] for key in ids}
            for (_,key,_),batch_rows in zip(tasks,pool.map(batch,tasks),strict=True):
                grid[key].extend(batch_rows)
            if len(grid)!=13 or any(len(v)!=len(rows) for v in grid.values()):
                raise ValueError('Missing drawings')
            print('Completed grid',n,flush=True)
    if before!=hashes():
        raise ValueError('Changed files')
    return before,counts,[(c,i) for c,i,_ in rows],grids
