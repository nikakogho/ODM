"""Challenge both front curves in two more bends and an arms-low pose."""
from hashlib import sha256
from pathlib import Path
from scripts import front_motion, front_trials, order_run

ROOT, JS = order_run.ROOT, Path(__file__).with_name('front_poses.js')
POSES = ('left-tuck','right-reach','arms-low')


def hashes():
    files = ('scripts/pose_trials.py','scripts/front_poses.js','project/front-motion.json')
    return {**front_motion.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    source = order_run.source
    tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
    grids = {}
    for n in front_trials.GRIDS:
        rows = order_run.batch(tasks,n,JS,frames=POSES,variants=front_trials.AMOUNTS)
        if len(rows)!=5428 or any(len(r)!=len(POSES) for r in rows):
            raise ValueError('Incomplete survey')
        grids[str(n)] = {key:[v[i] for v in rows] for i,key in enumerate(POSES)}
    if before!=hashes():
        raise ValueError('Inputs changed')
    return before,grids
