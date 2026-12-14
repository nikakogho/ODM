"""Compare the two existing survey poses on all builds, including earlier exceptions."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from scripts import chest_run

source = chest_run.prior.prior.run.source
ROOT = chest_run.ROOT


def hashes():
    return {**chest_run.hashes(),'scripts/chest_sample.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def compute():
    before = hashes()
    profiles = [{k:r[k] for k in source.rig.MM} for r in source.survey()]

    def job(tasks):
        result = source.control.call(dict(mode='survey',n=28,tasks=tasks),chest_run.JS)
        if len(result)!=len(tasks) or any(len(r)!=2 for r in result):
            raise ValueError('Incomplete results')
        return result

    with ThreadPoolExecutor(max_workers=7) as pool:
        rows = [r for batch in pool.map(job,[profiles[i:i+40] for i in range(0,len(profiles),40)]) for r in batch]
    if before!=hashes() or len(rows)!=5428:
        raise ValueError('Inputs changed')
    return before,rows
