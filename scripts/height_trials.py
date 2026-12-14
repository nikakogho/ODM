"""Hold volume fixed while changing vertical alignment on the existing frames."""
from hashlib import sha256
from pathlib import Path
import json
from scripts import pack_pose, order_run, relax_run

ROOT, JS = order_run.ROOT, Path(__file__).with_name('pack_height.js')
source = order_run.source


def hashes():
    names = ('scripts/height_trials.py','scripts/pack_height.js','project/pack-pose.json')
    return {**pack_pose.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in names}}


def compute(kind):
    before = hashes()
    grids = {}
    if kind=='survey':
        tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
        for n in (28,56):
            rows = order_run.batch(tasks,n,JS)
            if len(rows)!=5428 or any(len(r)!=3 for r in rows):
                raise ValueError('Incomplete survey')
            grids[str(n)] = {tag:[r[i] for r in rows] for i,tag in enumerate(('standing','step','left-bent'))}
    elif kind=='replay':
        _,frames = relax_run.rig_replay.sample()
        ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
        for n in (28,56):
            rows = relax_run.recorded([v for _,_,v in frames],ids,n,{},JS)
            if len(rows)!=8606:
                raise ValueError('Incomplete replay')
            grids[str(n)] = dict(recorded=rows)
    else:
        raise ValueError('Unknown sample')
    if before!=hashes():
        raise ValueError('Changed sources')
    return before,grids
