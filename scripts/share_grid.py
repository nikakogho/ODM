"""Test how virtual length redistribution changes local edge errors on full grids."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from scripts import grid_run as run, path_clips as study

ROOT, EPS = run.ROOT, 1.e-7
VARIANTS = ('fixed','sides','diagonal','partial')
METRICS = ('path','edge','pathAll','edgeAll')


def hashes():
    return {**run.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/share_grid.py','project/panel-share.json')}}


def summarize_rows(rows):
    result = dict(n=len(rows))
    for key in VARIANTS:
        part = result[key] = {}
        for m in METRICS:
            change = [r[key][m]-r['fixed'][m] for r in rows]
            part[m] = dict(**study.stats([r[key][m] for r in rows]),
                better=sum(v<-EPS for v in change),worse=sum(v>EPS for v in change),
                maxIncrease=round(max(0,max(change)),5))
        part['bothBetter'] = sum(all(r[key][m]<r['fixed'][m]-EPS for m in ('path','edge')) for r in rows)
        part['eitherWorse'] = sum(any(r[key][m]>r['fixed'][m]+EPS for m in ('path','edge')) for r in rows)
    return result


def by_build(rows):
    return [{k:{m:max(r[k][m] for r in group) for m in METRICS} for k in VARIANTS} for group in rows]


def summarize(data):
    before,tags,clips,survey = data
    if before!=run.hashes():
        raise ValueError('Changed sources')
    previous = json.loads((ROOT/'project/panel-share.json').read_bytes())['shoulders']
    out = dict(sources=hashes())
    for name,rows in [('recorded',clips),('survey',survey)]:
        out[name] = dict(drawings=summarize_rows([r for group in rows for r in group]),
                         builds=summarize_rows(by_build(rows)))
    out['clips'] = {c:summarize_rows([r for group in clips for r,k in zip(group,tags,strict=True) if k==c])
                    for c in sorted(set(tags))}
    for key,rows in [('all',out['recorded']['drawings']),*out['clips'].items()]:
        old = previous['all'] if key=='all' else previous['clips'][key]
        for new,prior in [('fixed','fixed'),('diagonal','diagonalChord'),('sides','sidesChord')]:
            for metric in ('median','mean','p95','worst','better','worse'):
                if rows[new]['path'][metric]!=old[prior][metric]:
                    raise ValueError('Different target '+key+' '+metric)
    return out


def report():
    before = hashes()
    out = summarize(run.compute())
    if before!=hashes():
        raise ValueError('Changed sources')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
