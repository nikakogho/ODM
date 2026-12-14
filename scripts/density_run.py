"""Recheck any affected right-step model at two higher ring resolutions."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from scripts import rim_sample

source = rim_sample.run.source
ROOT, JS = source.ROOT, Path(__file__).with_name('rim_density.js')


def hashes():
    files = ('project/rim-sample.json','scripts/density_run.py','scripts/rim_density.js')
    return {**rim_sample.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def batch(tasks,n):
    def job(data):
        rows = source.control.call(dict(tasks=data,n=n),JS)
        if len(rows)!=len(data):
            raise ValueError('Incomplete survey')
        return rows

    with ThreadPoolExecutor(max_workers=7) as pool:
        return [r for group in pool.map(job,[tasks[i:i+32] for i in range(0,len(tasks),32)]) for r in group]


def affected(r):
    return any(any(v.values()) for v in r.values())


def compute():
    before = hashes()
    tasks = [{k:r[k] for k in source.rig.MM} for r in source.survey()]
    rows = batch(tasks,28)
    selected = [p for p,r in zip(tasks,rows,strict=True) if affected(r)]
    finer = {str(n):batch(selected,n) for n in (56,112)}
    if len(rows)!=5428 or before!=hashes():
        raise ValueError('Changed inputs')
    return before,rows,finer
