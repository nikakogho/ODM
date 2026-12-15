"""Test whether the virtual transfer needs its intermediate pause."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import shared_pickup as prior

climb,read,require,ROOT = prior.climb,prior.read,prior.require,prior.ROOT
OUTPUT = 'project/smooth-pickup.json'


def sources():
    require(prior.sources()==read(prior.OUTPUT)['sources'],'Changed shared transfer')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/smooth_pickup.py',prior.OUTPUT)}


def smooth(t,start,mm):
    # Match the total request and the end of the motion, not the first pause.
    target = start-mm/1000-.01
    value,rate = climb.floor.schedule(t/2.5,start,target,0.)
    return value,rate/2.5


def run(job):
    kg,profile,dt,mm = job

    def relative(t,start,unused):
        return smooth(t,start,mm)

    with patch.object(climb,'schedule',relative),patch.object(climb,'DURATION',3.):
        return climb.run((kg,profile,dt))


def report():
    pin = sources()
    control = read(prior.OUTPUT)
    mm = control['referenceMm']
    jobs = [(r['kg'],r['profile'],r['dt'],mm) for r in control['runs']]
    with ProcessPoolExecutor(max_workers=6) as pool:
        runs = list(pool.map(run,jobs,timeout=600))
    for a,b in zip(control['runs'],runs,strict=True):
        require(a['trace'][0]==b['trace'][0],'Changed balanced start')
        if a['end']==b['end']==3:
            require(a['trace'][-1]['requestMm']==b['trace'][-1]['requestMm'],'Changed endpoint')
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
