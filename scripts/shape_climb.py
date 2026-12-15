"""Test the same tensioned climb on the other drawings at both mass endpoints."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scripts import climb_range as prior

climb,require,read,ROOT = prior.climb,prior.require,prior.read,prior.ROOT
OUTPUT = 'project/shape-climb.json'


def sources():
    require(prior.sources()==read(prior.OUTPUT)['sources'],'Changed middle comparison')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/shape_climb.py',prior.OUTPUT,'scripts/continuous_climb.py')}


def report():
    pin = sources()
    jobs = [(kg,shape,dt) for dt in climb.timed.STEPS for kg in (60,120)
            for shape in ('short','tall')]
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        runs = list(pool.map(climb.run,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
