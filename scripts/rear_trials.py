"""Compare the upper height control with different rear displacements."""
from hashlib import sha256
from pathlib import Path
from scripts import pack_challenge as prior

ROOT = prior.ROOT
JS = Path(__file__).with_name('pack_rear.js')


def hashes():
    files = ('project/pack-challenge.json','scripts/pack_rear.js','scripts/rear_trials.py')
    return {**prior.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    run = prior.rise.run.height_trials.order_run
    tasks = [{k:r[k] for k in run.source.rig.MM} for r in run.source.survey()]
    frames = {**prior.run.inputs(),'left-bent':'left-bent','step':'right-step','standing':'standing'}
    grids = {}
    for n in (28,56):
        result = run.batch(tasks,n,JS,frames=list(frames.values()))
        if len(result)!=5428 or any(len(row)!=len(frames) for row in result):
            raise ValueError('Changed survey')
        grids[str(n)] = {k:[r[j] for r in result] for j,k in enumerate(frames)}
        print('Grid',n,flush=True)
    if before!=hashes():
        raise ValueError('Inputs changed')
    return before,grids
