"""Pair band intersections with panel crossings and the directions at both joins."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import order_run as run

FIELDS = ('bands','waist','chest','deep','low','high','first','last')
KEYS = ('original','remesh','shift','direct')


def hashes():
    return {**run.hashes(),'scripts/band_order.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def summary(rows,fields=FIELDS):
    cases = {k:{i for i,r in enumerate(rows) if r[k]} for k in fields}
    names = {k:dict(sorted(Counter(n for r in rows for n in r[k]).items())) for k in fields if k!='bands'}
    return dict(n=len(rows),count={k:len(v) for k,v in cases.items()},names=names,
                withWaist={k:len(v & cases['waist']) for k,v in cases.items()},
                withBands={k:len(v & cases['bands']) for k,v in cases.items()})


def compare(a,b,fields=FIELDS):
    pairs = list(zip(a,b,strict=True))
    return {k:dict(added=sum(bool(r[k]) and not bool(l[k]) for l,r in pairs),
                   cleared=sum(bool(l[k]) and not bool(r[k]) for l,r in pairs),
                   changed=sum(l[k]!=r[k] for l,r in pairs)) for k in fields}


def summarize(data):
    before,grids = data
    if before!=run.hashes() or any(len(grids[n])!=5428 for n in ('28','56')):
        raise ValueError('Changed inputs')
    prior = json.loads((run.ROOT/'project/rim-sample.json').read_bytes())['step']
    out = dict(sources=hashes(),grids={},sampling={})
    for n,rows in grids.items():
        if any(len({v[k]['bands'] for k in KEYS})!=1 for v in rows):
            raise ValueError('Inspect changes to band crossings')
        result = out['grids'][n] = {k:summary([r[k] for r in rows]) for k in KEYS}
        if n=='28':
            for k in KEYS:
                ref = prior[k]
                for field,metric in [('deep','crossing'),('chest','either')]:
                    if result[k]['count'][field]!=ref[metric]['n']:
                        raise ValueError('Changed chest control')
                waist = {p+' / Waist':v for p,v in result[k]['names']['waist'].items()}
                if waist!={p:v for p,v in ref['hits']['byName'].items() if p.endswith(' / Waist')}:
                    raise ValueError('Changed belt control')
    for k in KEYS:
        out['sampling'][k] = compare(*[[r[k] for r in grids[n]] for n in ('28','56')])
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
