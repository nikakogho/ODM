"""Local upper-rim changes, retaining both rear panels and the previous lower rim."""
from hashlib import sha256
from pathlib import Path
from scripts import order_run

ROOT, JS = order_run.ROOT, Path(__file__).with_name('belt_front.js')
source = order_run.source
AMOUNTS = (0,4.5,9,13.5,18)


def hashes():
    files = ('desk/belt-front.js','scripts/front_run.py','scripts/belt_front.js')
    return {**order_run.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def compute():
    before = hashes()
    tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
    rows = {str(n):order_run.batch(tasks,n,JS,amounts=AMOUNTS) for n in (28,56)}
    if len(tasks)!=5428 or before!=hashes():
        raise ValueError('Changed survey or source')
    return before,rows
