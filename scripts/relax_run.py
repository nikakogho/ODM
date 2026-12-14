"""Check changed panel interiors against both unchanged surfaces and fixed targets."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from scripts import panel_opposition as prior, rig_replay

ROOT, JS = prior.ROOT, Path(__file__).with_name('relax_panels.js')
MODES = dict(original=['fixed',0],targets=['unanimous',0],fixed=['fixed',12],
             moving=['unanimous',12],longer=['unanimous',48])


def hashes():
    names = ('desk/panel-relax.js','scripts/relax_panels.js','scripts/relax_run.py',
             'project/panel-opposition.json')
    return {**prior.hashes(),**{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def recorded(frames,ids,n,variants,script=JS):
    tasks = [dict(id=p,start=i,end=min(i+85,len(frames))) for p in ids for i in range(0,len(frames),85)]

    def run(t):
        payload = dict(mode='recorded',tasks=[t],frames=frames,n=n,variants=variants)
        row, = prior.run.source.control.call(payload,script)
        if len(row)!=t['end']-t['start']:
            raise ValueError('Missing drawings')
        return row

    with ThreadPoolExecutor(max_workers=8) as pool:
        return [r for block in pool.map(run,tasks) for r in block]


def compute():
    before = hashes()
    schedule,frames = rig_replay.sample()
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    rows = recorded([v for _,_,v in frames],ids,28,MODES)
    if len(rows)!=8606 or hashes()!=before:
        raise ValueError('Incomplete replay or changed sources')
    return before,schedule,[(c,g) for c,g,_ in frames]*len(ids),rows
