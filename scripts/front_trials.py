"""Check both candidates against the full scene on the population and motion samples."""
from hashlib import sha256
import json
from pathlib import Path
from scripts import belt_front, order_run, relax_run

ROOT, JS = order_run.ROOT, Path(__file__).with_name('front_motion.js')
source = order_run.source
AMOUNTS = (0,13.5,18)
GRIDS = (28,56)


def hashes():
    files = ('scripts/front_motion.js','scripts/front_trials.py','project/belt-front.json')
    return {**belt_front.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute(kind):
    before = hashes()
    grids = {}
    if kind=='survey':
        tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
        for n in GRIDS:
            rows = order_run.batch(tasks,n,JS,variants=AMOUNTS)
            if len(rows)!=5428 or any(len(r)!=2 for r in rows):
                raise ValueError('Incomplete survey')
            grids[str(n)] = dict(standing=[a for a,_ in rows],step=[b for _,b in rows])
    elif kind=='replay':
        _,frames = relax_run.rig_replay.sample()
        ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
        for n in GRIDS:
            rows = relax_run.recorded([v for _,_,v in frames],ids,n,AMOUNTS,JS)
            if len(rows)!=8606:
                raise ValueError('Incomplete replay')
            grids[str(n)] = dict(recorded=rows)
    else:
        raise ValueError('Unknown sample')
    if before!=hashes():
        raise ValueError('Sources changed')
    return before,grids
