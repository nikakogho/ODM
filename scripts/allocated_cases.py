"""Separate 25 kg trial assigning harness, line and rollers to the lower segment."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import light_gear_cases as reference

ROOT,READ,runs = reference.ROOT,reference.READ,reference.runs
BASKET = 'project/basket-limits.json'
SUPPORT = 'project/traction-support.json'
stock = READ(BASKET)
harness, = [r['wornGrams']['M/L'] for r in stock['stock'] if r['harness']=='EXPERT' and r['count']==1]
lower = round(harness/1000+stock['lineKg']+READ(SUPPORT)['rollersKg'],6)
PLAN = dict(reference.PLAN,lowerKg=lower,upperKg=25-lower,
            comparison='Repeat the 25 kg trial with the harness, line and roller allowances below.')


def sources():
    return {**reference.sources(),**{p:sha256((ROOT/p).read_bytes()).hexdigest()
            for p in ('scripts/allocated_cases.py',BASKET,SUPPORT)}}


def adjust(cfg,original):
    return dict(reference.original_adjust(cfg,original),equipment=dict(mass_kg=25.,lower_fraction=lower/25))


def start(payload):
    with patch.object(reference,'adjust',adjust):
        return reference.start(payload)


def run(payload):
    with patch.object(reference,'adjust',adjust):
        reference.run(payload)


def generate(original,folder):
    hashes,grid,_ = runs.inputs()
    identity = sources()
    folder.mkdir()
    sub = folder/'shared'
    sub.mkdir()
    with ProcessPoolExecutor(max_workers=12) as pool:
        starts = list(pool.map(start,[(original,j) for j in grid if j[1][1][1]==0]))
        ready = reference.cases.eligible(starts)
        with (folder/'starts.json').open('x',encoding='utf-8') as fp:
            json.dump(dict(sources=identity,inputs=hashes,plan=PLAN,starts=starts),fp,allow_nan=False)
        print('Eligible',ready,flush=True)
        jobs = [(original,(sub,j,hashes,identity,'shared')) for j in grid if j[1][1][0] in ready]
        list(pool.map(run,jobs,timeout=runs.PLAN['batchSeconds']))
    if identity!=sources() or hashes!=runs.inputs()[0]:
        raise ValueError('Changed inputs')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['original','folder']:
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    generate(args.original,args.folder)
