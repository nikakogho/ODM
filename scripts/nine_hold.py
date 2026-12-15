"""Transfer two wider frame comparisons to the moving body and check stationary drift."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from hashlib import sha256
import json
from math import dist
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scripts import nine_branch as n

p,d,b,require = n.p,n.d,n.b,n.require
V,entry,inputs = p.V,p.h.entry,p.h.run.inputs
OUTPUT = 'project/nine-hold.json'
BRANCHES = (0.,1.9)
STEP = p.h.run.PLAN['settleStep']
CORNERS = (('tall',60),('short',120))


def sources():
    pin = n.sources()
    require(pin==b.read(n.OUTPUT)['sources'],'Changed frame comparison')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (n.OUTPUT,'scripts/nine_hold.py')}}


def jobs():
    return [(r['shape'],r['kg'],branch,dt) for r in b.read(n.OUTPUT)['rows']
            for branch in BRANCHES
            for dt in ([STEP/2,STEP] if (r['shape'],r['kg']) in CORNERS else [STEP])]


def layout(case,branch,cfg):
    shape,base,old,R,plane,boxes = case
    source, = [r for r in b.read(n.OUTPUT)['rows'] if (r['shape'],r['kg'])==(shape,base.kg)]
    info, = [x for x in source['info'] if x['branch']==branch]
    eyes = d.shifted_eyes([cfg['geometry'][s+'_eye_lower_local_m'] for s in ('left','right')])
    seg,*_,shifted = n.v.s.geometry(case,eyes,n.v.SHIFT,True)
    via = b.read(n.v.OUTPUT)
    bend = np.array(via['candidates'][via['selected']]['viaMm'])
    paths = []
    for j,sign in enumerate((-1,1)):
        under,out,rise,low,high = seg[j*5:j*5+5]
        mid = bend*[sign,1,1]
        attach = low[0] if branch==0 else .1*mid+.9*low[1]
        paths.extend([under,out,rise,[low[0],mid],[mid,low[1]],[attach,high[1]]])
    length,centre = d.centroid(np.array(paths),R)
    require(branch in BRANCHES and abs(length-info['lengthMm'])<1e-8,'Wrong layout')
    m,delta = d.distribute(base,centre,0.,info['frameKg'])
    require(abs(m.upperMass+base.kg*cfg['person']['lower_fraction']+7.01+
                info['frameKg']-base.kg-30)<1e-9,'Incorrect mass split')
    cfg['equipment']['lower_fraction'] += info['frameKg']/30
    for side,eye in zip(('left','right'),shifted-delta,strict=True):
        cfg['geometry'][side+'_eye_lower_local_m'] = eye.tolist()
    cfg['body']['lower_com_to_joint_local_m'] = [0.,*m.lower]
    cfg['body']['joint_to_upper_com_local_m'] = [0.,*m.upper]
    tips = tuple(tuple(map(float,v)) for v in np.array(p.read_tips())-delta)
    require(np.allclose(np.array(tips)[:,1:],m.tips,rtol=0,atol=1e-12)
            and np.allclose((shifted-delta)[:,1:],m.eye,rtol=0,atol=1e-12),'Changed local points')
    return m,tips


def setup(case,branch,folder,dt):
    cfg = p.h.config(folder,case[1].kg,dt)
    m,tips = layout(case,branch,cfg)
    q = m.balance(1.,span=.08)
    require(abs(q['ground'])<1e-9 and min(q['rows'])>0,'Unbalanced reference')
    ql,qu = p.quaternion(q['lower']),p.quaternion(q['upper'])
    pl = (0.,q['y'],q['z'])
    pu = V.add(V.add(pl,V.rotate(ql,(0.,*m.lower))),V.rotate(qu,(0.,*m.upper)))
    cfg['geometry']['initial_com_world_m'] = (np.array(pl)+(np.array(pu)-pl)*m.upperMass/(m.kg+30)).tolist()
    zero = (0.,0.,0.)
    adjusted = V._pack(pl,ql,zero,zero,pu,qu,zero,zero)
    return cfg,tips,adjusted,q['rows']


def prepare(job):
    shape,kg,branch,dt = job
    case, = [c for c in d.prepare() if (c[0],c[1].kg)==(shape,kg)]
    adapt,prepare_body,split = inputs.adapt,inputs.prepare,entry.wide.split
    first,final = [],[]
    peak = dict(positionM=0.,rotationChord=0.,loadN=0.,minPointN=1e9,checks=0)
    with p.h.run.replay.inputs() as folders:
        folder = folders['reference']
        cfg,tips,adjusted,rows = setup(case,branch,folder,dt)
        target = [x/2 for x in rows for _ in range(2)]
        def change(dyn,initial,orig,control):
            start = adapt(dyn,replace(initial,body_state_26=adjusted),orig,control)
            kin = V._kinematics(start[0].i22b.i21.a5b.body,start[1].body_state_26)
            require(dist(start[1].body_state_26,adjusted)<1e-10,'Pose moved on transfer')
            first.append((kin,p.h.base.forces(start,tips,split)))
            return start
        def capture(*args):
            out = prepare_body(*args)
            final.append(out)
            return out
        def observe(scene,kin,points):
            wall,loads,error = split(scene,kin,points)
            # Exclude the infinitesimal audit after the end of the four-second hold.
            if peak['checks']<=5*round(entry.PLAN['seconds']/dt):
                ref = first[0][0]
                for name,keys in [('positionM',('pl','pu')),('rotationChord',('ql','qu'))]:
                    peak[name] = max(peak[name],*(dist(kin[k],ref[k]) for k in keys))
                peak['loadN'] = max(peak['loadN'],*(abs(a-b) for a,b in zip(loads,target,strict=True)))
                peak['minPointN'] = min(peak['minPointN'],min(loads))
            peak['checks'] += 1
            return wall,loads,error
        with patch.object(entry,'setup',return_value=(cfg,tips,0.)),patch.object(inputs,'adapt',change), \
             patch.object(inputs,'prepare',capture),patch.object(entry.wide,'split',observe):
            r = entry.batch((folder,'branch',kg,dt))
    (_,forces), = first
    start, = final
    require(peak['checks']==r['calls'] and dist(r['startN'],forces['loadsN'])<1e-7
            and r['endHash']==entry.prior.DIGEST(start[1].body_state_26),'Lost hold evidence')
    peak['checks'] -= 13
    passed = (r['continuous'] and max(abs(forces['errorN']),abs(forces['pitchNm']))<1e-7
              and peak['loadN']<1e-6 and max(peak['positionM'],peak['rotationChord'])<1e-8)
    row = dict(shape=shape,kg=kg,branch=branch,dt=dt,staticRowsN=rows,initial=forces,
               peak=peak,passed=passed,tips=tips,eyes=start[2],adjustedHash=r['inputHash'],
               **{k:r[k] for k in ('endHash','badChecks','continuous','ready','gates','lossTicks')})
    return start,row


def evaluate(job):
    return prepare(job)[1]


def report():
    pin = sources()
    # Start the two slower repeats for each corner early.
    cases = sorted(jobs(),key=lambda job:job[-1])
    with ProcessPoolExecutor(max_workers=10) as pool:
        rows = list(pool.map(evaluate,cases,timeout=600))
    require(sources()==pin,'Changed inputs')
    return dict(sources=pin,seconds=entry.PLAN['seconds'],rows=rows,passed=all(r['passed'] for r in rows),
                disturbedHold=None,ascent=None,armClearance=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(len(data['rows']),data['passed'])
