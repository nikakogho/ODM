"""Audit both rings and adjoining panels on each survey drawing, keeping the builds paired."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from scripts import density_run, rim_density

source = density_run.source
ROOT, JS = source.ROOT, Path(__file__).with_name('band_order.js')


def hashes():
    files = ('project/rim-density.json','scripts/order_run.py','scripts/band_order.js')
    return {**rim_density.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def batch(tasks,n,script=JS,**options):
    def job(data):
        rows = source.control.call(dict(tasks=data,n=n,**options),script)
        if len(rows)!=len(data):
            raise ValueError('Incomplete survey')
        return rows

    with ThreadPoolExecutor(max_workers=7) as pool:
        return [r for group in pool.map(job,[tasks[i:i+40] for i in range(0,len(tasks),40)]) for r in group]


def compute():
    before = hashes()
    tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
    rows = {str(n):batch(tasks,n) for n in (28,56)}
    if len(tasks)!=5428 or before!=hashes():
        raise ValueError('Changed survey or source')
    return before,rows
