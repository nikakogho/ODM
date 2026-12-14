"""Check two moving chest joins on the same clock as the unmodified panel drawing."""
from hashlib import sha256
from pathlib import Path
import json
from scripts import relax_run as prior

ROOT, JS = prior.ROOT, Path(__file__).with_name('chest_rim.js')
KEYS = ('original','remesh','shift','direct')


def hashes():
    files = ('desk/chest-rim.js','scripts/chest_rim.js','scripts/chest_run.py',
             'scripts/relax_panels.py','project/relax-panels.json')
    return {**prior.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    _,frames = prior.rig_replay.sample()
    ids = [p['id'] for p in json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']]
    rows = prior.recorded([v for _,_,v in frames],ids,28,{},JS)
    if len(rows)!=8606 or before!=hashes():
        raise ValueError('Incomplete replay')
    return before,[(c,g) for c,g,_ in frames]*len(ids),rows
