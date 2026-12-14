"""Measure disagreement between torso estimates and grids at the selected adverse instant."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import exception_run as run, share_grid

GRIDS, MODES = ('28','56'), ('shoulders','chest','adjusted')


def hashes():
    return {**run.hashes(),**{k:sha256((run.ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/share_grid.py','scripts/share_exception.py')}}


def loss(v,key):
    return any(v[key][m]>v['fixed'][m]+share_grid.EPS for m in ('path','edge'))


def summarize(data):
    before,clip,group,rows = data
    if before!=run.hashes() or len(rows)!=5428:
        raise ValueError('Stale control')
    result = dict(sources=hashes(),clip=clip,group=group,n=len(rows))
    for n in GRIDS:
        result[n] = {m:share_grid.summarize_rows([r[n][m] for r in rows]) for m in MODES}
    for key in ('diagonal','partial'):
        flags = [[loss(r[n][m],key) for n in GRIDS for m in MODES] for r in rows]
        result[key] = dict(anyLoss=sum(map(any,flags)),alwaysLoss=sum(map(all,flags)),
            byModel={m:dict(both=sum(all(loss(r[n][m],key) for n in GRIDS) for r in rows),
                disagree=sum(loss(r['28'][m],key)!=loss(r['56'][m],key) for r in rows)) for m in MODES})
    return result


def report():
    before = hashes()
    result = summarize(run.compute())
    if before!=hashes():
        raise ValueError('Changed sources')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
