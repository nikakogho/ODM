"""Calculate standing and moving extrema on the unchanged current model in memory."""
from hashlib import sha256
import json
from pathlib import Path
from scripts import turn_check as control

ROOT, JS, rig = control.ROOT, Path(__file__).with_name('path_menu.js'), control.study.rig


def hashes():
    files = ('scripts/path_run.py','scripts/path_menu.js','scripts/band_settings.js','project/band-settings.json')
    return {**control.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in files}}


def survey():
    rows = rig.survey()
    if rig.report(rows)!=json.loads((ROOT/'project/rig-profiles.json').read_bytes()):
        raise ValueError('Changed survey')
    return rows


def compute(rows):
    before = hashes()
    tasks = [{k:r[k] for k in rig.MM} for r in rows]
    result = control.batches(tasks,'measure',size=175,script=JS)
    if before!=hashes():
        raise ValueError('Changed sources')
    return before,result
