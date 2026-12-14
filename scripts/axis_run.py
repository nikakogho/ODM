"""Recreate a paired sample for comparing uniform and lengthwise reference changes."""
from hashlib import sha256
from pathlib import Path
from scripts import path_span as span

source, ROOT = span.menu.source, span.ROOT
JS = Path(__file__).with_name('path_axis.js')


def hashes():
    files = ('scripts/path_axis.js','scripts/axis_run.py','project/path-span.json')
    return {**span.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in files}}


def compute():
    before = hashes()
    rows = source.survey()
    tasks = [{k:r[k] for k in source.rig.MM} for r in rows]
    result = source.control.batches(tasks,'measure',size=130,script=JS)
    if before!=hashes():
        raise ValueError('Changed sources')
    return before,result
