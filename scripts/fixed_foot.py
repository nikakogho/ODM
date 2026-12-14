"""Quasistatic comparison with one fixed sole edge and a tangential reaction."""
import argparse
from hashlib import sha256
import json
from math import radians
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from scripts import posture_path as path

read,ROOT,require,h = path.read,path.ROOT,path.require,path.h
pitch,turn = path.pitch,path.pitch.turn
OUTPUT = 'project/fixed-foot.json'


def sources():
    d = read(path.OUTPUT)
    require(d['sources']==path.sources(),'Changed unrestrained comparison')
    return {**d['sources'],path.OUTPUT:sha256((ROOT/path.OUTPUT).read_bytes()).hexdigest(),
            'scripts/fixed_foot.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def fixed(m,f,a,side,position):
    q = m.solve(a,f,side)
    # Use a material point of the sole at the prescribed world coordinate.
    z = position-q['contact']
    ey,ez = turn(m.eye,a)
    normal = f*m.weight*(m.anchor[1]-ez-z)/(m.anchor[0]-q['y']-ey)
    tips = [turn(v,a) for v in m.tips]
    loads = [m.stiffness*max(0,z+v[1]-m.wall) for v in tips]
    horizontal = sum(loads)-normal
    moment = normal*ey-sum(n*v[0] for n,v in zip(loads,tips))
    moment -= m.weight*f*(ez-q['centre'])+q['y']*horizontal
    error = moment-q['ground']*(q['contact']-q['centre'])
    return dict(q,z=z,rows=loads,normal=normal,horizontal=horizontal,pitch=error)


def positions(m):
    # Work backwards from the fully supported pose so that no tangential
    # floor force is needed when the vertical reaction vanishes.
    q = m.balance(1.)
    side = {'rear':0,'front':1}[q['mode']]
    return [q['z']+q['contact']+v[1]-m.sole[side][1] for v in m.sole]


def balance(m,f,targets):
    back,front = [fixed(m,f,m.flat,j,targets[j]) for j in (0,1)]
    if back['pitch']>=0>=front['pitch'] and f<1:
        return dict(front,mode='flat',contact=front['contact']+front['pitch']/front['ground'],pitch=0.)
    j = int(front['pitch']>0)
    def point(a):
        return fixed(m,f,a,j,targets[j])
    limit = m.flat+radians(1 if j else -1)
    a = brentq(lambda x:point(x)['pitch'],*sorted([m.flat,limit]),xtol=1e-14)
    return dict(point(a),mode=('rear','front')[j])


def case(original,shapes,cfg,ref):
    m = pitch.Model(**ref['model'])
    kg,name = ref['kg'],ref['profile']
    R = pitch.floor.frame.registration(kg)[0]
    dyn,state,eyes,_ = h.run.inputs.adapt(*original,cfg)
    scene = path.base.replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
    targets = positions(m)
    feet = np.array(shapes[name]['dense'])/1000
    checks,rows = [],[]
    for i in range(path.STEPS+1):
        f = i/path.STEPS
        q = balance(m,f,targets)
        H = q['horizontal']
        checks.append(path.validate(scene,state,eyes,feet,R,q,f,H))
        r = path.record(m,q,i)
        sides = {'front':[1],'rear':[0],'flat':[0,1]}[r['edge']]
        for side in sides:
            require(abs(r['footZmm'][side]-1000*targets[side])<1e-7,'Contact drift')
        require(f<1 or abs(H)<1e-7,'Floor reaction after transfer')
        rows.append(dict(r,horizontalN=H,ratio=abs(H)/q['ground'] if f<1 else None))
    peak = max(rows[:-1],key=lambda v:v['ratio'])
    start,end = rows[0],rows[-1]
    original_end = ref['samples'][-1]
    require(all(abs(end[k]-original_end[k])<1e-6 for k in ('tiltDeg','upperDeg','comYmm','comZmm')),
            'Different endpoint')
    maxima = np.max(checks,axis=0)
    delta = np.abs(np.diff([[r['tiltDeg'],r['upperDeg']] for r in rows],axis=0))
    changes = [j for j in range(1,len(rows)) if rows[j]['edge']!=rows[j-1]['edge']]
    used = {0,len(rows)-1,peak['i'],*changes}
    return dict(kg=kg,profile=name,firstMode=start['edge'],lastMode=end['edge'],
                switches=changes,peakRatio=peak['ratio'],peakAt=peak['i'],
                firstWallN=sum(start['rowsN']),minimumPointN=min(min(v['rowsN'])/2 for v in rows),
                maxStepDeg=float(delta.max()),coarseStepDeg=float(np.max(np.abs(np.diff(
                    [[r['tiltDeg'],r['upperDeg']] for r in rows[::2]],axis=0)))),
                maxLinear=float(maxima[0]),maxAngular=float(maxima[1]),peakJointNm=float(maxima[2]),
                peakWallUse=float(maxima[3]),samples=[r for r in rows if r['i']%10==0 or
                r['i'] in used or r['i']+1 in used])


def report():
    identity = sources()
    shapes = pitch.floor.shapes()
    original = path.prior.hold.reference()[:3]
    rows = []
    with h.run.replay.inputs() as dirs:
        for ref in read(path.OUTPUT)['cases']:
            cfg = h.config(dirs['reference'],ref['kg'],.001)
            rows.append(case(original,shapes,cfg,ref))
    require(sources()==identity,'Changed sources')
    return dict(sources=identity,steps=path.STEPS,cases=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
