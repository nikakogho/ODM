"""Separate a static endpoint computed in hindsight from the observed 120 kg return."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

from scripts import stance_return as study

ROOT,read,require = study.ROOT,study.read,study.require
OUTPUT = 'project/heavy-return.json'


def sources():
    require(read(study.OUTPUT)['sources']==study.sources(),'Changed return baseline')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/heavy_return.py',study.OUTPUT,study.stance.OUTPUT)}


def report():
    pin = sources()
    jobs = [(120,dt,'hindsight') for dt in study.replay.timed.STEPS]
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs = list(pool.map(study.run,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    return assemble(runs)


def assemble(runs):
    pin = sources()
    require({(r['kg'],r['dt'],r['method']) for r in runs}==
            {(120,dt,'hindsight') for dt in study.replay.timed.STEPS} and len(runs)==2,'Wrong cases')
    for r in runs:
        prior, = [x for x in read(study.OUTPUT)['runs'] if x['kg']==120 and x['dt']==r['dt']]
        require(r['trace'][:221]==prior['trace'][:221] and r['sample']==prior['sample'],
                'Different touchdown or observation')
        r['earlierTargetMm'] = prior['targetMm']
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
