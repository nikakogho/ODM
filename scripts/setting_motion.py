"""Freeze a single upper and hip scale per drawing. Compare nine options across base sizes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import panel_bands as bands

p,menu,read,ROOT = bands.p,bands.p.menu,bands.read,bands.ROOT
OUTPUT = 'project/setting-motion.json'
SPLITS = dict(one=[9],two=[4,5],twoReverse=[5,4],three=[3,3,3])


def sources():
    if read(bands.OUTPUT)['sources']!=bands.sources():
        raise ValueError('Changed group study')
    return {**bands.sources(),bands.OUTPUT:sha256((ROOT/bands.OUTPUT).read_bytes()).hexdigest(),
            'scripts/setting_motion.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def combine(a,b):
    return np.stack((np.minimum(a[:,:,0],b[:,:,0]),np.maximum(a[:,:,1],b[:,:,1])),axis=2)


def centers(targets,n):
    # Split the most variable log-scale into parts proportional to the option counts.
    if len(targets)<n or n<1:
        raise ValueError('Too few drawings for menu')
    if n==1:
        return np.median(targets,axis=0,keepdims=True)
    axis = np.var(np.log(targets),axis=0).argmax()
    ordered = targets[targets[:,axis].argsort(kind='stable')]
    left = n//2
    k = len(targets)*left//n
    return np.vstack([centers(ordered[:k],left),centers(ordered[k:],n-left)])


def pick(bounds,options):
    errors = np.stack([menu.score(bounds,np.broadcast_to(x,bounds.shape[:2])) for x in options],axis=1)
    return options[menu.pick(errors)]


def fit(standing,train,groups,allocation):
    options = []
    chosen = np.empty_like(standing[~train,:,0])
    for k,n in enumerate(allocation):
        pool = centers(standing[train&(groups==k)].mean(2),n)
        options.append(pool)
        mask = groups[~train]==k
        chosen[mask] = pick(standing[~train][mask],pool)
    union = np.vstack(options)
    if len(np.unique(union,axis=0))!=sum(allocation):
        raise ValueError('Repeated choice')
    free = pick(standing[~train],union)
    if (menu.score(standing[~train],free)>menu.score(standing[~train],chosen)+menu.EPS).any():
        raise ValueError('Wrong pooled choice')
    return chosen,free


def held_out(rows,standing,spans):
    fold = np.array([int(sha256(f'ODM:{i}'.encode()).hexdigest(),16)%5 for i in range(len(rows))])
    field = np.array([r['torso'] for r in rows])
    out = {}
    for i in range(5):
        train = fold!=i
        x,y = spans[train],field[train]
        cuts = {1:[],2:[p.choose(x,y)['limit']],3:bands.choose(x,y)['limits']}
        for name,sizes in SPLITS.items():
            groups = np.searchsorted(cuts[len(sizes)],field)
            fixed,pooled = fit(standing,train,groups,sizes)
            out.setdefault(name,np.empty_like(standing[:,:,0]))[~train] = fixed
            if name!='one':
                out.setdefault(name+'Pooled',np.empty_like(standing[:,:,0]))[~train] = pooled
    return out,fold


def paired(current,reference):
    a,b = current,reference
    gain = a['standing']<b['standing']-menu.EPS
    loss = a['motion']>b['motion']+menu.EPS
    return dict(standing=menu.compare(a['standing'],b['standing']),
                motion=menu.compare(a['motion'],b['motion']),
                motionPath=menu.compare(a['motionPath'],b['motionPath']),
                reversed=int((gain&loss).sum()),
                bothWorse=int((loss&(a['motionPath']>b['motionPath']+menu.EPS)).sum()))


def analyze(rows,data):
    previous = read(p.panels.OUTPUT)
    if p.panels.analyze(rows,data)!={k:previous[k] for k in ('columns','summaries')}:
        raise ValueError('Different drawings')
    checks = {}
    for phase in ('standing','motion'):
        path,edge = [menu.bounds(data[1],m,phase) for m in ('path','edge')]
        checks[phase+'Path'] = path
        checks[phase] = combine(path,edge)
        if not np.allclose(checks[phase],edge,rtol=0,atol=1e-12):
            raise ValueError('Path outside edge bounds')
    checks['all'] = combine(checks['standing'],checks['motion'])
    standing = checks['standing']
    v = np.column_stack([checks[k].mean(2) for k in ('standingPath','standing')])
    settings,fold = held_out(rows,standing,v)
    original = menu.settings(standing)
    settings.update(linked=original['linked9'],individual=original['continuous'],
                    hindsight=checks['all'].mean(2))
    errors = {k:{label:menu.score(bounds,choice) for label,bounds in checks.items()}
              for k,choice in settings.items()}
    for e in errors.values():
        if ((e['all']<errors['hindsight']['all']-menu.EPS).any() or
                (e['standing']<errors['individual']['standing']-menu.EPS).any()):
            raise ValueError('Violated continuous lower bound')
    stats = {k:{m:menu.stats(x) for m,x in e.items()} for k,e in errors.items()}
    if stats['linked']['motion']!=read(p.panels.CONTROL)['edge']['motion']['linked9']:
        raise ValueError('Changed nine-setting control')
    best = checks['all']
    floor = 100*(best[:,:,1]-best[:,:,0])/best.sum(2)
    if not np.allclose(floor.max(axis=1),errors['hindsight']['all']):
        raise ValueError('Inconsistent bound')
    return dict(n=len(rows),movingPoses=16,allocation=SPLITS,summary=stats,
                byFold={k:[menu.stats(e['motion'][fold==i])['p95'] for i in range(5)] for k,e in errors.items()},
                vsOne={k:paired(e,errors['one']) for k,e in errors.items() if k!='one'},
                vsRestricted={k:paired(errors[k+'Pooled'],errors[k]) for k in SPLITS if k!='one'},
                limitingFamily=menu.compare(floor[:,1],floor[:,0]),
                minimumByFamily={label:menu.stats(floor[:,j]) for j,label in enumerate(['upper','hip'])})


def report():
    identity = sources()
    rows = menu.source.survey()
    result = analyze(rows,menu.source.compute(rows))
    if identity!=sources():
        raise ValueError('Changed inputs')
    return dict(sources=identity,**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
