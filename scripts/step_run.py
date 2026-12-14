"""Recompute both resolutions for the selected builds. Never write individual results."""
from hashlib import sha256
from pathlib import Path
from scripts import turn_direction as direction

control, ROOT = direction.control, direction.ROOT
JS = Path(__file__).with_name('step_replay.js')


def hashes():
    names = ('scripts/step_replay.js','scripts/step_run.py','scripts/rig_bands.js','project/turn-direction.json')
    return {**direction.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def compute():
    before = hashes()
    frames, indices, _ = control.recover()
    j, = indices
    tasks = control.selected()
    rows = control.batches(tasks,'replay',frames,size=6,script=JS)
    if hashes()!=before:
        raise ValueError('Changed sources')
    if any(len(r[n])!=17+len(frames) for r in rows for n in control.GRIDS):
        raise ValueError('Missing poses')
    return before,rows,17+j
