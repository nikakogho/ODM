"""How much does linking the upper and lower sizes cost in the current virtual model?"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scripts import path_run as source

ROOT = source.ROOT
THREE, NINE = np.array([.9,1.,1.1]), np.arange(900,1101,25)/1000
EPS = 1e-8


def hashes():
    return {**source.hashes(),'scripts/path_menu.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def bounds(rows,metric,phase):
    a = np.asarray([v[phase][metric] for v in rows],dtype=float)
    if (a.shape!=(len(rows),2,2) or not np.isfinite(a).all() or
            (a<=0).any() or (a[:,:,0]>a[:,:,1]).any()):
        raise ValueError('Invalid extrema')
    return a


def loss(b,scales):
    # One value per build, family and possible scale. Both extrema must fit.
    return 100*np.maximum(1-b[:,:,0,None]/scales,b[:,:,1,None]/scales-1)


def pick(costs):
    return np.argmax(costs<=np.min(costs,axis=-1,keepdims=True)+EPS,axis=-1)


def settings(b):
    three = loss(b,THREE)
    nine = loss(b,NINE)
    linked = lambda v:np.repeat(v[:,None],2,axis=1)
    return dict(fixed=np.ones(b.shape[:2]),linked3=linked(THREE[pick(three.max(axis=1))]),
                linked9=linked(NINE[pick(nine.max(axis=1))]),split3=THREE[pick(three)],
                split9=NINE[pick(nine)],continuous=b.mean(axis=2))


def score(b,choice):
    return np.max(loss(b,choice[:,:,None])[:,:,0],axis=1)


def stats(values):
    v = np.sort(values)
    return {k:round(float(x),5) for k,x in [('mean',v.mean()),('median',np.median(v)),
            ('p95',v[(95*len(v)-1)//100]),('worst',v[-1])]}


def compare(a,b):
    return dict(better=int((a<b-EPS).sum()),worse=int((a>b+EPS).sum()),
                tie=int((np.abs(a-b)<=EPS).sum()))


def evaluate(rows,metric):
    b = bounds(rows,metric,'standing')
    selections = settings(b)
    result = dict(differentScales={k:int((abs(v[:,0]-v[:,1])>EPS).sum()) for k,v in selections.items()})
    for phase in ('standing','motion'):
        data = bounds(rows,metric,phase)
        scores = {k:score(data,v) for k,v in selections.items()}
        block = result[phase] = {k:stats(v) for k,v in scores.items()}
        for a,c in [('split3','linked9'),('split3','linked3'),('split9','linked9'),
                    ('split9','split3'),('continuous','split9')]:
            block[a+'Vs'+c] = compare(scores[a],scores[c])
            if phase=='standing' and (a,c)!=('split3','linked9') and block[a+'Vs'+c]['worse']:
                raise ValueError('Dominance failure')
        other = bounds(rows,'edge' if metric=='path' else 'path',phase)
        cross = {k:score(other,v) for k,v in selections.items()}
        block['otherMetric'] = {k:stats(v) for k,v in cross.items()}
        block['otherMetric']['split3Vslinked9'] = compare(cross['split3'],cross['linked9'])
    return result


def summarize(data):
    before,rows = data
    if before!=source.hashes() or len(rows)!=5428:
        raise ValueError('Missing builds or changed inputs')
    return dict(sources=hashes(),n=len(rows),movingPoses=16,
                path=evaluate(rows,'path'),edge=evaluate(rows,'edge'))


def report():
    before = hashes()
    result = summarize(source.compute(source.survey()))
    if before!=hashes():
        raise ValueError('Sources changed')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
