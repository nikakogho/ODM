"""Can observed leg bending improve held-out thigh-marker prediction? No motion traces saved."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scripts import hip_origin as hip

ROOT = hip.ROOT
MODES = ('fixed','bend','weighted')


def hashes():
    names = ('scripts/thigh_turn.py','project/hip-origin.json')
    return {**hip.hashes(), **{n:sha256((ROOT/n).read_bytes()).hexdigest() for n in names}}


def angles(d,side,base):
    knee = d[side+'KNE']
    frame = hip.frame(knee,base)
    # The local Y axis points from knee towards the waist. A bend towards
    # the rear projects the lower leg onto negative Z in an untwisted model.
    lower = hip.rig.unit(d[side+'ANK']-knee)
    x,_,z = np.einsum('nji,nj->in',frame,-lower)
    return frame,np.arctan2(x,z),np.hypot(x,z)


def orient(frame,angle):
    c,s = np.cos(angle)[:,None],np.sin(angle)[:,None]
    x,y,z = frame.transpose(2,0,1)
    return np.stack((c*x-s*z,y,s*x+c*z),axis=2)


def rotations(d,side,base):
    f,angle,strength = angles(d,side,base)
    return dict(fixed=f,bend=orient(f,angle),weighted=orient(f,angle*strength)),strength


def compare(train,test,side,method):
    centres = hip.centres(train,side)
    a,b = [hip.origin(d,side,method,centres) for d in (train,test)]
    train_frames, u = rotations(train,side,a)
    test_frames, v = rotations(test,side,b)
    t = side+'THI'
    fit = np.isfinite(train[t]).all(axis=1)
    valid = np.isfinite(test[t]).all(axis=1)
    result = {}
    for key,threshold in [('all',0),('bent',.5)]:
        training = fit&(u>=threshold)
        score = valid&(v>=threshold)
        row = result[key] = dict(train=int(training.sum()),n=int(score.sum()))
        for name,x,y in [('origin',a,b),('knee',train[side+'KNE'],test[side+'KNE'])]:
            entry = row[name] = {}
            for mode in MODES:
                first,second = train_frames[mode][training],test_frames[mode][score]
                offset = np.einsum('nji,nj->ni',first,(train[t]-x)[training]).mean(axis=0)
                predicted = y[score]+second@offset
                errors = np.linalg.norm(predicted-test[t][score],axis=1)
                if mode=='fixed':
                    baseline = errors
                entry[mode] = dict(**hip.stats(errors),closer=int((errors<baseline).sum()))
    return result


def report():
    before = hashes()
    prev = json.loads((ROOT/'project/hip-origin.json').read_bytes())
    if prev['sources']!=hip.hashes():
        raise ValueError('Changed previous sources')
    out = dict(sources=before,units='mm')
    for sample in ('sampled','full'):
        data = hip.inputs(sample=='sampled')
        out[sample] = {}
        for c,(test,_) in data.items():
            other, = set(data)-{c}
            clip = out[sample][c] = {}
            for side in hip.SIDES:
                clip[side] = {}
                for method in hip.METHODS:
                    r = clip[side][method] = compare(data[other][0],test,side,method)
                    old = prev[sample][c][side]
                    if r['all']['n']!=old['complete'] or any(r['all'][k]['fixed']!=old[method][k]
                            for k in ('origin','knee') if method=='waist'):
                        raise ValueError('Changed original control')
                    for k in ('origin','knee'):
                        if any(r['all'][k]['fixed'][v]!=old[method][k][v] for v in ('median','p90','rmse')):
                            raise ValueError('Changed alternative control')
    if hashes()!=before:
        raise ValueError('Changed inputs')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
