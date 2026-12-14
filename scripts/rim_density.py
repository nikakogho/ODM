"""Vary panel intervals and face diagonals independently, then refine rings on flagged drawings."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from scripts import density_run as run


def hashes():
    return {**run.hashes(),'scripts/rim_density.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def summarize(data):
    before,rows,finer = data
    if before!=run.hashes() or len(rows)!=5428:
        raise ValueError('Changed survey')
    selected = [r for r in rows if run.affected(r)]
    out = dict(sources=hashes(),n=len(rows),selected=len(selected),grids={},ringChanges={})
    for k in ('8a','8b','16a','16b','32a','32b'):
        group = out['grids'][k] = {}
        for field in ('waist','band','away','fold','other'):
            names = [r[k][field] for r in rows]
            group[field] = dict(n=sum(map(bool,names)),byName=dict(sorted(Counter(x for v in names for x in v).items())),
                modelChanges=sum(bool(r[k][field])!=bool(r['8a'][field]) for r in rows),
                panelChanges=sum(set(r[k][field])!=set(r['8a'][field]) for r in rows))
    for n in ('56','112'):
        out['ringChanges'][n] = sum(a!=b for a,b in zip(selected,finer[n],strict=True))
    old = json.loads((run.ROOT/'project/rim-sample.json').read_bytes())['step']['direct']
    ref = out['grids']['8a']
    if ref['fold']['n'] or ref['other']['n']:
        raise ValueError('Unexpected folds or panel crossings')
    for key,other,name in [('waist','hits','Waist'),('band','either','Chest'),('away','crossing','Chest')]:
        if ref[key]['n']!=old[other]['n'] or {
            p+' / '+name:v for p,v in ref[key]['byName'].items()}!=old[other]['byName']:
            raise ValueError('Changed control')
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
