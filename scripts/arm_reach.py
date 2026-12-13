"""Geometric reach of an ideal freely rotating upper-arm segment. No physical fit inference."""
import argparse
import csv
from hashlib import sha256
import io
import json
import math
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from scripts import fit_study, span_proxy

ROOT, V = span_proxy.ROOT, span_proxy.V
PLAN = ROOT/'work/arm-reach-v1/protocol.json'
DATA = ROOT/'project/arm-reach.json'
FIELDS = ('weightkg','biacromialbreadth','acromialheight','waistheightomphalion',
          'acromionradialelength','chestdepth')
DEPTHS = ('back','middle','front')
EPS = 1e-5


def survey():
    rows = []
    for label,(count,digest) in fit_study.FILES.items():
        path = f'{fit_study.MIRROR}/ANSUR%20II%20{label}%20Public.csv'
        with urlopen(path,timeout=30) as response:
            raw = response.read()
        fit_study.read_file(raw,count,digest)
        for sample in csv.DictReader(io.StringIO(raw.decode('latin-1'))):
            if 600<=int(sample['weightkg'])<=1200:
                rows.append([int(sample[k]) for k in FIELDS])
    values = np.asarray(rows,dtype=int)
    if len(values)!=5428 or values.min()<=0 or np.any(values[:,2]<=values[:,3]):
        raise ValueError('Unexpected sample')
    return values


def replay_mass(mass_tenths):
    return ((mass_tenths+50)//100)*10


def segments(run,joint):
    """Mirror left side to +X. Express both lines relative to the upper body's joint."""
    lines = []
    for f in run['frames']:
        q = V.quat_normalize(f['upper_q'])
        if math.dist(V.sub(f['upper'],V.rotate(q,joint)),f['joint'])>1e-7:
            raise ValueError('Inconsistent upper joint')
        for side in span_proxy.SIDES:
            ends = []
            for k in ('_eye','_anchor'):
                x,y,z = V.rotate(V.quat_conjugate(q),V.sub(f[side+k],f['joint']))
                ends.append((-x if side=='left' else x,y,z))
            lines.append(ends)
    result = np.array(lines)
    if not np.isfinite(result).all() or np.any(np.linalg.norm(result[:,0]-result[:,1],axis=1)==0):
        raise ValueError('Invalid line segment')
    return result


def distances(points,lines):
    a = lines[:,0]
    d = lines[:,1]-a
    diff = points[:,None,:]-a
    t = np.clip(np.einsum('bfi,fi->bf',diff,d)/np.einsum('fi,fi->f',d,d),0,1)
    delta = diff-t[:,:,None]*d
    return np.sqrt(np.einsum('bfi,bfi->bf',delta,delta))


def scalar(p,line):
    # Orthogonal length via area of the triangle, with endpoint checks.
    a,b = line
    ab,ap,bp = V.sub(b,a),V.sub(p,a),V.sub(p,b)
    if V.dot(ab,ap)<=0:
        return math.dist(a,p)
    if V.dot(ab,bp)>=0:
        return math.dist(b,p)
    return math.hypot(*V.cross(ab,ap))/math.hypot(*ab)


def count(margin):
    """Minimum gap over both sides for each profile and timestamp."""
    closest = margin.min(axis=1)
    return dict(any_frame=int((closest < -EPS).sum()),
                every_frame=int((margin.max(axis=1)<-EPS).sum()),
                never=int((closest>EPS).sum()),
                borderline=int((np.abs(closest)<=EPS).sum()),
                near_at_least_once=int((np.abs(margin)<=EPS).any(axis=1).sum()))


def group(rows,lines):
    # A straight downward zero-width segment cannot meet a line lying entirely farther out.
    x = rows[:,1]/2000
    if not lines[:,:,0].min()>x.max()+EPS:
        raise ValueError('Lateral exclusion not established')
    y = (rows[:,2]-rows[:,3])/1000
    radius = rows[:,4]/1000
    results,observations = {},[]
    for name,factor in zip(DEPTHS,(-.5,0.,.5),strict=True):
        points = np.column_stack((x,y,factor*rows[:,5]/1000))
        batches = []
        for k in range(0,len(rows),96):
            chunk = points[k:k+96]
            ds = distances(chunk,lines)
            for i in (0,len(chunk)-1):
                for j in (0,1,len(lines)//2,len(lines)-1):
                    if abs(scalar(chunk[i],lines[j])-ds[i,j])>1e-10:
                        raise ValueError('Distance checks disagree')
            batches.append(ds.reshape(len(chunk),-1,2).min(axis=2))
        margins = np.concatenate(batches)-radius[:,None]
        results[name] = count(margins)
        observations.append(margins.min(axis=1))
    extremes = np.stack(observations)
    results['changed'] = int(((extremes.min(axis=0)<-EPS)&(extremes.max(axis=0)>EPS)).sum())
    return dict(n=len(rows),down_excluded=len(rows),**results)


def report():
    movie = json.loads(span_proxy.DATA.read_bytes())
    _,joint = span_proxy.registration(movie)
    cases = survey()
    mass = replay_mass(cases[:,0])
    bands = []
    for run in movie['runs']:
        kg = run['person_kg']
        rows = cases[mass==kg]
        bands.append(dict(kg=kg,frames=len(run['frames']),**group(rows,segments(run,joint))))
    if sum(b['n'] for b in bands)!=len(cases):
        raise ValueError('Unassigned profiles')
    total = {key:sum(r[key] for r in bands) for key in ('n','down_excluded','changed')}
    for name in DEPTHS:
        total[name] = {key:sum(r[name][key] for r in bands) for key in bands[0][name]}
    paths = [PLAN,Path(__file__),Path(fit_study.__file__),Path(span_proxy.__file__),span_proxy.DATA,
             ROOT/'simulation/scenarios/stage_08a_multibody_3d.json']
    return dict(scope=__doc__,tolerance_m=EPS,
                sources={p.relative_to(ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths},
                survey_hashes={k:v[1] for k,v in fit_study.FILES.items()},
                endpoints_n={str(kg):int((cases[:,0]==kg*10).sum()) for kg in (60,120)},
                bands=bands,total=total)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(data,indent=2,allow_nan=False),file=out)
    print(data['total'])
