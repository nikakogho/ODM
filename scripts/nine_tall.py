"""Transfer both static row comparisons to the tall sole and rear plane."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_row_heavy as model

ROOT,read,require = model.ROOT,model.read,model.require
SHAPE,PLANE = 'tall',160
MASSES = (60,120)
OUTPUT = 'project/nine-tall.json'


def sources():
    return {**model.sources(),'scripts/nine_tall.py':sha256(Path(__file__).read_bytes()).hexdigest()}


@contextmanager
def profile(kg):
    require(kg in MASSES,'Unexpected mass')
    preload = model.frame.depth.prior
    original = preload.validate
    floor = preload.p.pitch.floor
    feet = floor.shapes()
    def validate(*args):
        # Only the earlier validation adapter contains a literal short-foot
        # selection. Supply the dense tall sole for that one call.
        with patch.object(floor,'shapes',lambda:dict(feet,short=feet[SHAPE])):
            return original(*args)
    with patch.multiple(model,KG=kg,SHAPE=SHAPE,PLANE=PLANE), \
         patch.object(model.motion,'PLANE',PLANE),patch.object(preload,'validate',validate):
        yield


def prepare(kg,case='revised'):
    with profile(kg):
        return model.prepare(case)


def row(key):
    kg,case = key
    with profile(kg):
        result = model.row(case)
    print(kg,case,result['heelMm'],result['stop'],flush=True)
    return dict(result,kg=kg)


def report():
    pin = sources()
    jobs = [(kg,case) for kg in MASSES for case in model.CASES]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(row,jobs,timeout=240))
    require(pin==sources(),'Changed static inputs')
    return dict(sources=pin,shape=SHAPE,planeMm=PLANE,rows=rows,
                loadedMotion=None,physicalFit=None,pricedDrive=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
