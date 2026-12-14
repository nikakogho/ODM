"""Ablate the frame adjustment while retaining force-based initialization."""
import argparse
from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

from scripts import entry_distance as reference

ROOT,READ,require,entry = reference.ROOT,reference.READ,reference.require,reference.entry
OUTPUT = 'project/fixed-entry.json'
PLAN = dict(reference.PLAN,variants=['frame','both'],scope='Freeze mean frame, then also fix line eyes. Predict distance again.')


def sources():
    d = READ(reference.OUTPUT)
    require(d['sources']==reference.sources() and d['plan']==reference.PLAN,'Changed distance test')
    return {**d['sources'],reference.OUTPUT:sha256((ROOT/reference.OUTPUT).read_bytes()).hexdigest(),
            'scripts/fixed_entry.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def batch(job):
    folder,mode,kg,dt,variant = job
    cfg,old,offset = entry.setup(folder,mode,kg)
    fixed = tuple(map(tuple,READ(entry.mid.source.OUTPUT)['meanTips']))
    for a,b in zip(fixed,old,strict=True):
        require(a[:2]==b[:2] and abs(1000*(b[2]-a[2])-offset)<1e-9,'Unexpected frame difference')
    source_hash = entry.prior.DIGEST(cfg)
    if variant=='both':
        cfg = deepcopy(cfg)
        middle = entry.mid.config(folder,mode)
        for side in ('left','right'):
            key = side+'_eye_lower_local_m'
            cfg['geometry'][key] = middle['geometry'][key]
    with patch.object(entry,'setup',return_value=(cfg,fixed,0.)):
        row = reference.batch(job[:4])
    require(row['offsetMm']==0 and row['inputHash']==entry.prior.DIGEST(cfg),'Unexpected input change')
    return dict(row,variant=variant,originalHash=source_hash)


def report(args):
    identity = sources()
    jobs = [(args[m],m,k,t,v) for t,m,k,v in product(PLAN['dt'],PLAN['modes'],PLAN['kg'],PLAN['variants'])
            if not (v=='both' and k==90)]
    with ProcessPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(batch,jobs,timeout=600))
    # The 90 kg inputs already use the midpoint eyes. Do not count them as new runs.
    for r in results[:]:
        if r['kg']==90:
            require(r['inputHash']==entry.prior.DIGEST(entry.mid.config(args[r['mode']],r['mode'])),
                    'Cannot reuse a different start')
            results.append(dict(r,variant='both',reused='frame'))
    require(len(results)==36 and sources()==identity,'Incomplete study')
    return dict(plan=PLAN,sources=identity,rows=results)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in [*PLAN['modes'],'output']:
        parser.add_argument('--'+k,type=Path,required=True)
    args = parser.parse_args()
    data = report(vars(args))
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
