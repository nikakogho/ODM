"""Hold posed surfaces fixed and compare the local edges of changing reference panels."""
from hashlib import sha256
from pathlib import Path
from scripts import share_run

ROOT, JS = share_run.ROOT, Path(__file__).with_name('share_grid.js')
source = share_run.replay.source


def hashes():
    files = ('scripts/share_grid.js','scripts/grid_run.py','desk/panel-lengths.js')
    return {**share_run.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    _,_,frames = share_run.torso.samples()
    profiles = share_run.json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']
    clips = source.control.batches([p['id'] for p in profiles],'recorded',frames,size=1,script=JS)
    items = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
    survey = source.control.batches(items,'survey',size=150,script=JS)
    if hashes()!=before:
        raise ValueError('Changed sources')
    if len(clips)!=13 or len(survey)!=5428 or any(len(r)!=662 for r in clips) or any(len(r)!=16 for r in survey):
        raise ValueError('Incomplete runs')
    return before,[c for c,_,_ in frames],clips,survey
