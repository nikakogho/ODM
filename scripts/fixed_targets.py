"""Disentangle base proportions from motion by relaxing the fixed targets."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import setting_motion as frozen

menu,read,ROOT = frozen.menu,frozen.read,frozen.ROOT
OUTPUT = 'project/fixed-targets.json'
JS = Path(__file__).with_suffix('.js')


def sources():
    if read(frozen.OUTPUT)['sources']!=frozen.sources():
        raise ValueError('Changed motion comparison')
    paths = [frozen.OUTPUT,'scripts/fixed_targets.js','scripts/fixed_targets.py']
    return {**frozen.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}}


def counts(rows):
    def hist(values):
        return dict(Counter(values).most_common())
    return dict(panel=hist(r['name'] for r in rows),short=hist(r['short'] for r in rows),
                long=hist(r['long'] for r in rows),
                pair=hist(r['short']+' to '+r['long'] for r in rows),
                location=hist(r['name']+' '+','.join(map(str,r['location'])) for r in rows))


def summarize(rows):
    checks = ('family','panel','local','noTurns')
    a = np.array([[[r[f][k] for k in checks] for f in ('upper','lower')] for r in rows])
    if not np.isfinite(a).all() or (np.diff(a,axis=2)>menu.EPS).any() or a.min()<0 or a.max()>=100:
        raise ValueError('Bad nested bound')
    best = a.max(axis=1)
    out = {k:{key:menu.stats(v[:,i]) for i,key in enumerate(checks)}
           for k,v in [('upper',a[:,0]),('hip',a[:,1]),('combined',best)]}
    out['upperLimits'] = {key:int((a[:,0,i]>a[:,1,i]+menu.EPS).sum()) for i,key in enumerate(checks)}
    out['hipLimits'] = {key:int((a[:,1,i]>a[:,0,i]+menu.EPS).sum()) for i,key in enumerate(checks)}
    out['change'] = {key:menu.compare(best[:,i],best[:,i-1]) for i,key in enumerate(checks) if i}
    out['limiting'] = counts([r['upper' if i==0 else 'lower'] for r,i in zip(rows,a[:,:,2].argmax(1),strict=True)])
    return out


def report():
    identity = sources()
    tasks = [{k:r[k] for k in menu.source.rig.MM} for r in menu.source.survey()]
    rows = menu.source.control.batches(tasks,'measure',size=120,script=JS)
    result = {metric:summarize([r[metric] for r in rows]) for metric in ('edge','path')}
    prior = read(frozen.OUTPUT)
    if len(rows)!=prior['n'] or result['edge']['combined']['family']!=prior['summary']['hindsight']['all']:
        raise ValueError('Different inputs or family minimum')
    for f in ('upper','hip'):
        if result['edge'][f]['family']!=prior['minimumByFamily'][f]:
            raise ValueError('Different panel model')
    if sources()!=identity:
        raise ValueError('Changed inputs')
    return dict(sources=identity,n=len(rows),**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    with_data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(with_data,stream,indent=2,allow_nan=False)
        stream.write('\n')
