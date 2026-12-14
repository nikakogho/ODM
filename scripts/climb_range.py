"""Repeat the continuous unoccupied climb at both wearer-mass endpoints."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scripts import continuous_climb as climb

ROOT,read,require = climb.ROOT,climb.read,climb.require
OUTPUT = 'project/climb-range.json'


def sources():
    previous = climb.sources()
    reference = read(climb.OUTPUT)
    require(previous==reference['sources'],'Changed first climb')
    require(all(r['prefixChecked']==121 and r['end']==climb.DURATION and not r['stop']
                for r in reference['runs']),'First resolve the middle example')
    return {**previous,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (climb.OUTPUT,'scripts/climb_range.py')}}


def report():
    identity = sources()
    jobs = [(kg,'middle',dt) for dt in climb.timed.STEPS for kg in (60,120)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        runs = list(pool.map(climb.run,jobs,timeout=600))
    require(identity==sources(),'Changed inputs')
    return dict(sources=identity,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
