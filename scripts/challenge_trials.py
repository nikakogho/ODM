"""Transfer the limiting postures from the replay to the paired survey measurements."""
from hashlib import sha256
from pathlib import Path
import json
from scripts import pack_rise as rise, pack_markers as markers

ROOT = rise.ROOT
JS = Path(__file__).with_name('rise_challenge.js')
TIMES = (('01_04',7),('01_04',14),('01_02',1238),('01_02',1239),('01_02',1383))


def hashes():
    names = ('project/pack-rise.json','project/pack-markers.json','scripts/challenge_trials.py',
             'scripts/rise_challenge.js')
    return {**rise.hashes(),**markers.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}}


def inputs():
    _,frames = rise.run.frame_trials.frames()
    table = {(clip,i):q for clip,i,q in frames}
    keys = [clip+'-'+str(i) for clip,i in TIMES]
    selected = dict(zip(keys,[table[v] for v in TIMES],strict=True))
    indices,variants,_,_ = markers.paired()
    for key,(clip,i) in zip(keys,TIMES,strict=True):
        if clip==markers.CLIP:
            j = indices.tolist().index(i)
            if variants[j]!=selected[key]:
                raise ValueError('Pose mismatch')
            selected[key+'-four'] = variants[len(indices)+j]
    return selected


def compute():
    before = hashes()
    poses = inputs()
    run = rise.run.height_trials.order_run
    tasks = [{k:r[k] for k in run.source.rig.MM} for r in run.source.survey()]
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    if len(ids)!=13 or len(tasks)!=5428:
        raise ValueError('Sample changed')
    grids = {}
    for n in (28,56):
        grid = grids[str(n)] = {}
        for key,people in [('examples',ids),('survey',tasks)]:
            frames = poses if key=='survey' else {**poses,'left-bent':'left-bent','step':'right-step'}
            result = run.batch(people,n,JS,frames=list(frames.values()))
            if len(result)!=len(people) or any(len(row)!=len(frames) for row in result):
                raise ValueError('Short result')
            grid[key] = {k:[r[j] for r in result] for j,k in enumerate(frames)}
        print('Grid',n,flush=True)
    if before!=hashes():
        raise ValueError('Inputs changed')
    return before,grids
