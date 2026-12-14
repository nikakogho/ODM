"""Test movement-dependent reference choices against both archives and the left-turn exception."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scripts import opposition_run as run, path_menu

ROOT = run.ROOT
EPS=1e-7
METRICS=('path','edge','pathAll','edgeAll')


def hashes():
    return {**run.hashes(),'scripts/panel_opposition.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def stats(rows,old=None):
    result = dict(n=len(rows))
    base = np.array([[r['fixed'][k] for k in METRICS] for r in rows])
    prior = np.array([[r['partial'][k] for k in METRICS] for r in rows])
    for key in run.RULES:
        actual = np.array([[r[key][k] for k in METRICS] for r in rows])
        if not np.isfinite(actual).all():
            raise ValueError('Non-finite score')
        diffs = actual-base
        active = np.array([r[key].get('active',0) for r in rows])
        worse = np.any(diffs[:,:2]>EPS,axis=1)
        lost = np.any(prior[:,:2]-base[:,:2]>EPS,axis=1)
        out = result[key] = dict(bothBetter=int(np.all(diffs[:,:2]<-EPS,axis=1).sum()),
            eitherWorse=int(worse.sum()),newLoss=int((worse & ~lost).sum()),
            retainedLoss=int((worse & lost).sum()),inactive=int((active==0).sum()),
            onePair=int((active==1).sum()),twoPairs=int((active==2).sum()))
        for i,metric in enumerate(METRICS):
            out[metric] = dict(**path_menu.stats(actual[:,i]),worse=int((diffs[:,i]>EPS).sum()),
                               maxIncrease=round(float(max(0,diffs[:,i].max())),5))
        if old and key in ('fixed','partial'):
            for metric in METRICS:
                for name,v in out[metric].items():
                    if old[key][metric][name]!=v:
                        raise ValueError('Changed control '+key+' '+metric+' '+name)
    return result


def summarize(data):
    before,tags,clips,survey = data
    if before!=run.hashes():
        raise ValueError('Stale data')
    grid = json.loads((ROOT/'project/share-grid.json').read_bytes())
    adverse = json.loads((ROOT/'project/share-exception.json').read_bytes())
    out = dict(sources=hashes(),survey=stats([r for p in survey for r in p['survey']],grid['survey']['drawings']))
    out['recorded'] = {}
    for mode in run.MODES:
        prior = grid['recorded']['drawings'] if mode=='shoulders' else None
        out['recorded'][mode] = stats([r[mode] for p in clips for r in p],prior)
    out['byClip'] = {tag:stats([r['shoulders'] for p in clips for r,c in zip(p,tags,strict=True) if c==tag],
                                 grid['clips'][tag]) for tag in sorted(set(tags))}
    out['turn'] = {}
    for mode in run.MODES:
        entries = {n:stats([r['turn'][n][mode] for r in survey],adverse[n][mode]) for n in run.GRIDS}
        for p in survey:
            pair = [p['turn'][n][mode] for n in run.GRIDS]
            if any(abs(pair[0][k][m]-pair[1][k][m])>EPS for k in run.RULES for m in METRICS):
                raise ValueError('Inspect grid dependence')
        out['turn'][mode] = entries['28']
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
