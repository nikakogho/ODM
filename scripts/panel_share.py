"""Compare equal and opposite changes to virtual panel length targets, grouped by torso estimate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import share_run, path_clips as study

ROOT = share_run.ROOT
GROUPS = ('shoulders','chest','adjusted')
KEYS = ('fixed','together','sides','across','diagonal','togetherChord','sidesChord','acrossChord','diagonalChord')
EPS = 1e-7


def hashes():
    return {**share_run.hashes(),'scripts/panel_share.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def summary(rows):
    result = dict(n=len(rows))
    for key in KEYS:
        values = [v[key] for v in rows]
        result[key] = dict(**study.stats(values),
            better=sum(v[key]<v['fixed']-EPS for v in rows),
            worse=sum(v[key]>v['fixed']+EPS for v in rows),
            full=study.stats([max(v[key],v['hip']) for v in rows]),
            hipsDominate=sum(v[key]<v['hip']-EPS for v in rows))
    result['diagonalVsSides'] = dict(
        idealBetter=sum(v['diagonal']<v['sides']-EPS for v in rows),
        idealWorse=sum(v['diagonal']>v['sides']+EPS for v in rows),
        chordBetter=sum(v['diagonalChord']<v['sidesChord']-EPS for v in rows),
        chordWorse=sum(v['diagonalChord']>v['sidesChord']+EPS for v in rows))
    return result


def summarize(data):
    before,schedule,tags,rows = data
    if before!=share_run.hashes() or len(rows)!=13 or len(tags)!=662:
        raise ValueError('Wrong inputs')
    out = dict(sources=hashes(),schedule=schedule)
    for k in GROUPS:
        flat = [s[k] for group in rows for s in group]
        out[k] = dict(all=summary(flat),clips={c:summary([s[k] for group in rows for s,(clip,_) in
                     zip(group,tags,strict=True) if clip==c]) for c in schedule})
    out['agreement'] = dict(
        betterAll=sum(all(row[k]['diagonalChord']<row[k]['fixed']-EPS for k in GROUPS)
                      for group in rows for row in group),
        worseAny=sum(any(row[k]['diagonalChord']>row[k]['fixed']+EPS for k in GROUPS)
                     for group in rows for row in group))
    return out


def report():
    before = hashes()
    out = summarize(share_run.compute())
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
