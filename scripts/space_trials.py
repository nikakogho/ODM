"""Hold the virtual front dip and rear rotation fixed while varying the two box envelopes."""
from hashlib import sha256
import json
from pathlib import Path
from scripts import block_fit, order_run, front_motion, relax_run

ROOT, JS = order_run.ROOT, Path(__file__).with_name('pack_motion.js')
source = order_run.source
GRIDS = (28,56)


def hashes():
    names = ('scripts/space_trials.py','scripts/pack_motion.js','desk/pack-size.js','project/block-fit.json',
             'project/front-motion.json')
    return {**block_fit.hashes(),**front_motion.hashes(),
            **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def compute(kind):
    before = hashes()
    grids = {}
    if kind=='survey':
        tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
        for n in GRIDS:
            rows = order_run.batch(tasks,n,JS)
            if len(rows)!=5428 or any(len(r)!=2 for r in rows):
                raise ValueError('Incomplete survey')
            grids[str(n)] = dict(standing=[r[0] for r in rows],step=[r[1] for r in rows])
    elif kind=='replay':
        _,frames = relax_run.rig_replay.sample()
        ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
        for n in GRIDS:
            rows = relax_run.recorded([v for _,_,v in frames],ids,n,{},JS)
            if len(rows)!=8606:
                raise ValueError('Incomplete replay')
            grids[str(n)] = dict(recorded=rows)
    else:
        raise ValueError('Unknown sample')
    if before!=hashes():
        raise ValueError('Changed sources')
    return before,grids
