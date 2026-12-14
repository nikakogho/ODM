"""Paired front-rim comparison in the right step, including untouched direct joins."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import front_run as run, band_order

FIELDS = band_order.FIELDS+('fold',)


def hashes():
    files = ('scripts/belt_front.py','project/band-order.json')
    return {**run.hashes(),**band_order.hashes(),**{k:sha256((run.ROOT/k).read_bytes()).hexdigest() for k in files}}


def summarize(data):
    before,grids = data
    if before!=run.hashes() or any(len(grids[n])!=5428 for n in ('28','56')):
        raise ValueError('Changed inputs')
    prior = json.loads((run.ROOT/'project/band-order.json').read_bytes())['grids']
    out = dict(sources=hashes(),grids={},sampling={})
    for n,rows in grids.items():
        control = [r['0'] for r in rows]
        if band_order.summary(control)!=prior[n]['direct']:
            raise ValueError('Direct control changed')
        group = out['grids'][n] = {}
        for amount in run.AMOUNTS:
            key = str(amount)
            v = [r[key] for r in rows]
            group[key] = dict(**band_order.summary(v,FIELDS),changes=band_order.compare(control,v,FIELDS))
    for amount in run.AMOUNTS:
        key = str(amount)
        out['sampling'][key] = band_order.compare(*[[r[key] for r in grids[n]] for n in ('28','56')],FIELDS)
    return out


def report():
    before = hashes()
    result = summarize(run.compute())
    if hashes()!=before:
        raise ValueError('Changed sources')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
