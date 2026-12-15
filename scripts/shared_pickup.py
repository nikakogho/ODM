"""Test one relative take-up in the first three seconds of the virtual climb."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import shape_climb as shapes

climb,read,require,ROOT = shapes.climb,shapes.read,shapes.require,shapes.ROOT
OUTPUT = 'project/shared-pickup.json'


def sources():
    require(shapes.sources()==read(shapes.OUTPUT)['sources'],'Changed ascent inputs')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            ('scripts/shared_pickup.py',shapes.OUTPUT,shapes.prior.OUTPUT,climb.OUTPUT)}


def controls():
    return read(shapes.OUTPUT)['runs']+read(shapes.prior.OUTPUT)['runs']


def reference_mm():
    values = {r['trace'][60]['requestMm'] for r in read(climb.OUTPUT)['runs']}
    require(len(values)==1,'Reference differs between grids')
    return values.pop()


def run(job):
    kg,profile,dt,mm = job
    original = climb.schedule

    def relative(t,start,unused):
        return original(t,start,start-mm/1000)

    # Keep the individually balanced, tensioned start and all model limits.
    # Do not use the static endpoint for this drawing in the motion request.
    with patch.object(climb,'schedule',relative),patch.object(climb,'DURATION',3.):
        return climb.run((kg,profile,dt))


def report():
    pin = sources()
    reference = reference_mm()
    old = controls()
    jobs = [(r['kg'],r['profile'],r['dt'],reference) for r in old]
    with ProcessPoolExecutor(max_workers=6) as pool:
        runs = list(pool.map(run,jobs,timeout=600))
    for a,b in zip(old,runs,strict=True):
        require(a['trace'][0]==b['trace'][0],'Changed balanced start')
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,referenceMm=reference,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
