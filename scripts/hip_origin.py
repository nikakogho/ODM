"""Cross-clip tests of upper-leg direction estimates. Save only errors and counts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scripts import rig_replay as replay

ROOT, rig = replay.ROOT, replay.rig
METHODS = ('waist','constant','separate','mirrored')
SIDES = ('L','R')


def hashes():
    return {**replay.sources(), 'scripts/hip_origin.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def project(raw):
    points, _ = rig.project(raw)
    keep = np.logical_and.reduce([np.isfinite(raw[k]).all(axis=1) for k in rig.LABELS])
    a,b,c = (raw[k][keep] for k in ('LBWT','RBWT','RFWT'))
    x = rig.unit(b-a)
    y = rig.unit(np.cross(x,c-b))
    z = np.cross(y,x)
    def local(name):
        v = raw[name][keep]-(a+c)/2
        return np.stack((rig.dot(v,x)+.5*rig.dot(c-b,x),rig.dot(v,y),rig.dot(v,z)),axis=1)
    for name in rig.LABELS:
        np.testing.assert_allclose(local(name),points[name],rtol=0,atol=1e-9)
    return {**points, **{s+'THI':local(s+'THI') for s in SIDES}}


def inputs(sampled=True):
    if any(s+'THI' in rig.LABELS for s in SIDES):
        raise ValueError('Target used for source clock')
    data = {}
    for clip in rig.source.PLAN['files']:
        raw = rig.source.load(clip,rig.LABELS+['LTHI','RTHI'])
        selected,counts = replay.scheduled(raw)
        d = project(raw)
        if not sampled:
            selected = np.ones(len(selected),dtype=bool)
            counts = dict(planned=len(raw['LBWT']),kept=len(selected),omitted=len(raw['LBWT'])-len(selected))
        data[clip] = ({k:v[selected] for k,v in d.items()},counts)
    return data


def sphere(knee):
    # Start at the algebraic sphere centre then minimise squared radial residuals.
    if knee.ndim!=2 or knee.shape[1]!=3 or not np.isfinite(knee).all():
        raise ValueError('Invalid knee points')
    q = knee-knee.mean(axis=0)
    offset,_,rank,_ = np.linalg.lstsq(2*q,np.sum(q*q,axis=1),rcond=None)
    if rank!=3:
        raise ValueError('No three-dimensional spread')
    centre = knee.mean(axis=0)+offset
    for _ in range(60):
        v = centre-knee
        d = np.linalg.norm(v,axis=1)
        jac = rig.unit(v)
        delta,_,rank,_ = np.linalg.lstsq(jac-jac.mean(axis=0),d.mean()-d,rcond=None)
        if rank!=3:
            raise ValueError('Unidentified centre')
        if np.linalg.norm(delta)<1e-7:
            return centre
        for step in range(18):
            candidate = centre+delta/(2**step)
            if np.var(np.linalg.norm(knee-candidate,axis=1)) <= np.var(d)+1e-10:
                centre = candidate
                break
        else:
            raise ValueError('Failed sphere step')
    raise ValueError('Failed sphere fit')


def waist(points,side):
    return (points['RFWT']+points['RBWT'])*.5*np.array([-1 if side=='L' else 1,1,1])


def centres(train,side):
    sign = np.array([-1 if side=='L' else 1,1,1])
    pool = np.concatenate((train['LKNE']*[-1,1,1],train['RKNE']))
    return dict(constant=waist(train,side).mean(axis=0),separate=sphere(train[side+'KNE']),
                mirrored=sign*sphere(pool))


def origin(points,side,method,fitted):
    if method=='waist':
        return waist(points,side)
    return np.broadcast_to(fitted[method],points[side+'KNE'].shape)


def frame(knee,root):
    # Same right-handed basis and fallback as rigModel.frame(hip,-upperLeg).
    y = rig.unit(root-knee)
    hint = np.where((abs(y[:,0])>.997)[:,None],[0.,0.,1.],[1.,0.,0.])
    z = rig.unit(np.cross(hint,y))
    return np.stack((np.cross(y,z),y,z),axis=2)


def estimate(a,b,train_root,test_root,side,anchor):
    k,t = side+'KNE',side+'THI'
    fit = np.isfinite(a[t]).all(axis=1)
    if not fit.any():
        raise ValueError('Missing thigh marker')
    left,right = frame(a[k],train_root),frame(b[k],test_root)
    if anchor=='knee':
        train_root,test_root = a[k],b[k]
    elif anchor!='origin':
        raise ValueError('Unknown reference')
    offset = np.einsum('nji,nj->ni',left[fit],(a[t]-train_root)[fit]).mean(axis=0)
    return test_root+right@offset


def stats(errors):
    v = np.asarray(errors)
    if not len(v) or not np.isfinite(v).all():
        raise ValueError('Invalid residuals')
    return dict(median=round(float(np.median(v)),3),p90=round(float(np.percentile(v,90)),3),
                rmse=round(float(np.sqrt(np.mean(v*v))),3))


def compare(a,b,side):
    fit = centres(a,side)
    k,t = side+'KNE',side+'THI'
    valid = np.isfinite(b[t]).all(axis=1)
    result = dict(complete=int(valid.sum()),omitted=int((~valid).sum()),
                  trained=int(np.isfinite(a[t]).all(axis=1).sum()))
    ref = None
    for key in METHODS:
        u,v = origin(a,side,key,fit),origin(b,side,key,fit)
        current = result[key] = {}
        radius = np.linalg.norm(a[k]-u,axis=1).mean()
        current['radial'] = stats(abs(np.linalg.norm(b[k]-v,axis=1)-radius))
        direction = rig.unit(b[k]-v)
        if key=='waist':
            ref = direction
            np.testing.assert_allclose(ref,rig.features(b)[0][:,4 if side=='L' else 8],rtol=0,atol=1e-10)
            baseline = {}
        else:
            current['angle'] = stats(np.degrees(np.arccos(np.clip(rig.dot(direction,ref),-1,1))))
        for anchor in ('origin','knee'):
            predictions = estimate(a,b,u,v,side,anchor)
            errors = np.linalg.norm((predictions-b[t])[valid],axis=1)
            if key=='waist':
                baseline[anchor] = errors
            current[anchor] = dict(**stats(errors),closer=int((errors<baseline[anchor]).sum()))
    return result


def report():
    before = hashes()
    out = dict(sources=before,units='Position errors in mm, direction differences in degrees')
    for name in ('sampled','full'):
        data = inputs(name=='sampled')
        results = out[name] = {}
        for clip,(test,counts) in data.items():
            other, = set(data)-{clip}
            results[clip] = dict(trainedOn=other,clock=counts,
                                 **{s:compare(data[other][0],test,s) for s in SIDES})
    if before!=hashes():
        raise ValueError('Inputs changed')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as dest:
        print(json.dumps(result,indent=2,allow_nan=False),file=dest)
