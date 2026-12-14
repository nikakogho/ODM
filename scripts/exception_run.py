"""Locate the exceptions on the 13 controls before testing the selected time on more builds."""
from hashlib import sha256
import json
from pathlib import Path
from scripts import grid_run as grid

ROOT, JS = grid.ROOT, Path(__file__).with_name('share_exception.js')


def hashes():
    names = ('scripts/share_exception.js','scripts/exception_run.py','project/share-grid.json')
    return {**grid.hashes(),**{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def compute():
    before = hashes()
    _,_,frames = grid.share_run.torso.samples()
    profiles = json.loads((ROOT/'project/rig-profiles.json').read_bytes())['profiles']
    clips = grid.source.control.batches([p['id'] for p in profiles],'recorded',frames,size=1,script=grid.JS)
    old = json.loads((ROOT/'project/share-grid.json').read_bytes())['recorded']['drawings']
    times = set()
    for variant in ('partial','diagonal'):
        flagged = [j for group in clips for j,r in enumerate(group)
                   if r[variant]['edge']>r['fixed']['edge']+1e-7]
        if len(flagged)!=old[variant]['edge']['worse']:
            raise ValueError('Exception count changed')
        times.update(flagged)
    j, = times
    clip,group,cases = frames[j]
    tasks = [{k:r[k] for k in grid.source.rig.MM} for r in grid.source.survey()]
    rows = grid.source.control.batches(tasks,'challenge',cases,size=80,script=JS)
    if before!=hashes() or len(rows)!=5428:
        raise ValueError('Incomplete cases')
    return before,clip,group,rows
