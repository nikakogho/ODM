"""Compare moving a fixed pair of mass proxies to the lower segment at full support."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import sin, cos, hypot
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scripts import nine_front as front, nine_stagger as stagger

g, b, path = front.groups, front.b, front.path
ROOT, read, require, V = path.ROOT, path.read, path.require, path.V
turn = path.pitch.turn
OUTPUT = 'project/nine-pelvis.json'
PAIR = 7.
LEVELS = (0, -100, -200)


def sources():
    pin = stagger.sources()
    require(pin==read(stagger.OUTPUT)['sources'] and read(stagger.OUTPUT)['excluded'],
            'Check previous geometry decision')
    return {**pin, **{p:sha256((ROOT/p).read_bytes()).hexdigest()
                      for p in (stagger.OUTPUT, 'scripts/nine_pelvis.py')}}


def upper_model(base, items, extra, offset):
    # Freeze the old lower mass centre as a temporary reference. Transfer the
    # pair to this point first, then add its own joint-relative displacement.
    kept = [v for v in items if v['key']!='brake']
    masses = [g.WEIGHTS[v['key']] for v in kept]
    M = base.upperMass-PAIR
    require(len(kept)==7 and abs(sum(masses)-12.3)<1e-9 and
            abs(M-.45*base.kg-extra-sum(masses))<1e-9, 'Changed upper mass')
    moments = [sum(w*v['centre'][i] for w,v in zip(masses,kept,strict=True)) for i in (1,2)]
    y = ((.45*base.kg+extra)*base.upper[0]+.001*moments[0])/M
    z = .001*(moments[1]+extra*offset)/M
    require(M*base.gravity*hypot(y,z)<base.spring, 'Check multiple torso roots')
    return replace(base, upperMass=M, upper=(y,z))


def recenter(model, y, z):
    mass = model.kg+30-model.upperMass
    delta = tuple((u+.001*v)*PAIR/mass for u,v in zip(model.lower,(y,z),strict=True))
    def shift(v):
        return tuple(a-d for a,d in zip(v,delta,strict=True))
    return replace(model, lower=shift(model.lower), eye=shift(model.eye),
                   tips=tuple(map(shift,model.tips))), (0.,*delta)


def position(model, items, a):
    q = model.solve(a,1.,b.edge(a,model))
    require(0<a<.3 and abs(q['upper']-a)<model.limit, 'Check pitch interval')
    s,c = sin(a),cos(a)
    # Horizontal distance from hinge to required pair centre in world axes.
    hinge = turn(model.lower,a)[1]
    reach = 1000*(-q['pitch']/(PAIR*model.gravity)-hinge)
    available = 1000*(model.wall-q['z']-hinge)
    gap = available-reach-75*s-27.45*c
    u = q['upper']
    upper_gap = min(available-v['centre'][1]*sin(u)-v['centre'][2]*cos(u)
                    -.5*(v['mm'][1]*abs(sin(u))+v['mm'][2]*abs(cos(u)))
                    for v in items if v['key']!='brake')
    return dict(angle=a, sharePct=100*b.share(q), wallMm=gap, upperWallMm=upper_gap,
                depthMm={str(y):(reach-y*s)/c for y in LEVELS})


def window(model,items,lo,hi):
    # Sample for monotonicity, then refine the binding wall constraint.
    rows = [position(model,items,float(a)) for a in np.linspace(lo,hi,129)]
    for u,v in zip(rows,rows[1:]):
        require(u['wallMm']>v['wallMm'] and all(u['depthMm'][k]<v['depthMm'][k]
                for k in u['depthMm']), 'Revisit nonmonotone sweep')
    require(min(v['upperWallMm'] for v in rows)>0 and rows[-1]['wallMm']<0,
            'Check binding wall or upper group')
    end = None
    if rows[0]['wallMm']>=0:
        angle = brentq(lambda a:position(model,items,a)['wallMm'],lo,hi,xtol=1e-14)
        end = position(model,items,angle)
        require(abs(end['wallMm'])<1e-6,'Wall boundary mismatch')
    return dict(start=rows[0],end=end)


def check(model,y,z,a,scene,state,eyes,feet,R):
    # Independent calculation with the true lower mass centre. Translate every
    # lower-local point, retaining the world hinge, wall and attachment geometry.
    m,delta = recenter(model,y,z)
    q = m.solve(a,1.,b.edge(a,m))
    old = model.solve(a,1.,b.edge(a,model))
    require(abs(q['pitch'])<1e-7 and b.share(q)>=.1-1e-8,'Inverse mismatch')
    np.testing.assert_allclose(q['rows'],old['rows'],rtol=0,atol=1e-7)
    cfg = scene.i21.a5b
    body = replace(cfg.body,lower_com_to_joint_local_m=(0.,*m.lower),
                   joint_to_upper_com_local_m=(0.,*m.upper))
    require(abs(body.upper_mass_kg-m.upperMass)<1e-9 and
            abs(body.total_mass_kg-m.kg-30)<1e-9,'Changed total')
    cfg = replace(cfg,body=body)
    scene = replace(scene,i21=replace(scene.i21,a5b=cfg))
    pl = (0.,q['y'],q['z'])
    ql,qu = path.quaternion(a),path.quaternion(q['upper'])
    joint = V.add(pl,V.rotate(ql,body.lower_com_to_joint_local_m))
    pu = V.add(joint,V.rotate(qu,body.joint_to_upper_com_local_m))
    zero = (0.,0.,0.)
    coords = V._pack(pl,ql,zero,zero,pu,qu,zero,zero)
    def translate(v):
        w = V.sub(v,delta)
        ref = V.add((0.,old['y'],old['z']),V.rotate(ql,v))
        require(V.norm(V.sub(V.add(pl,V.rotate(ql,w)),ref))<1e-9,'Moved geometry')
        return w
    translate((0.,*model.lower))
    tips = tuple(map(translate,path.read_tips()))
    wall,loads,_ = path.base.wide.split(scene,V._kinematics(body,coords),tips)
    require(not wall.saturated and max(abs(x+y0-r) for x,y0,r in
            zip(loads[::2],loads[1::2],q['rows'],strict=True))<1e-7,'Wall mismatch')
    ports = path.h.run.inputs.energy.PhysicsPorts(tuple(map(translate,eyes)),'consistent')
    lines = [ports.line_state(cfg,k,coords,state.projectiles[k]) for k in ('left','right')]
    tension = m.weight/sum(v['direction'][1] for v in lines)
    force,moment = wall.force_n,wall.torque_about_lower_n_m
    for line in lines:
        pull = V.scale(line['direction'],tension)
        force = V.add(force,pull)
        moment = V.add(moment,V.cross(V.sub(line['fairlead'],pl),pull))
    out = V.body_derivative(body,coords,lower_force_n=force,lower_torque_n_m=moment)
    d = out.derivative
    linear,angular = max(V.norm(d[7:10]),V.norm(d[20:23])),max(V.norm(d[10:13]),V.norm(d[23:26]))
    B = np.array([V.rotate(ql,v) for v in np.eye(3)])
    sole = feet@R.T@B+np.asarray(joint)
    require(max(linear,angular)<1e-6 and out.joint_position_gap_m<1e-9 and
            np.max(abs(sole[:,:,1].min(1)))<1e-9,'Validation error')
    return dict(linear=linear,angular=angular)


def summary(rows):
    out = {}
    for name in g.SCENARIOS:
        cases = [r['windows'][name] for r in rows]
        valid = [v for v in cases if v['end'] is not None]
        ranges = {}
        for y in map(str,LEVELS):
            lo = max(row['start']['depthMm'][y] for row in cases)
            hi = min((row['end']['depthMm'][y] for row in valid),default=None)
            ranges[y] = dict(minMm=lo,maxMm=hi if len(valid)==len(cases) else None,
                             common=len(valid)==len(cases) and lo<hi)
        out[name] = dict(count=len(valid),ranges=ranges,
                         worstStartGapMm=min(v['start']['wallMm'] for v in cases))
    return out


def report():
    pin = sources()
    info,tests = g.prepare()
    prior = read(front.OUTPUT)
    data = front.geometry(prior['settings']['extraMm'])
    masses = read('project/nine-boxes.json')['massCases']
    require(masses['catalogue']['brakePairKg']==PAIR and info['lowerKg']==7.01 and
            masses['listing']['beforeHarnessKg']>30,'Mass mismatch')
    old = prior['results'][0]
    rows,errors,models = [],[],{}
    for mode,p,base,height,lo,hi,low,high in tests:
        if mode!='flat':
            continue
        items = data[p]['groups'][0]
        ref, = [v for v in old['cases'] if (v['kg'],v['shape'])==(base.kg,p)]
        plane = info['planesMm'][p]
        require(all(items[i]['mm']==[150,150,54.9] for i in (7,8)), 'Changed proxies')
        _,y,z = g.centre(items)
        require(abs(z+ref['rearMm'])<1e-8 and abs(y-info['layouts']['flat']['heightMm'])<1e-8,
                'Changed original centres')
        a0,a1 = b.window(base)
        windows = {}
        for name,offset in zip(g.SCENARIOS,(0,-plane,plane),strict=True):
            effective = -z-offset*info['remainingUpperKg']/info['boxKg']
            require((low<=effective<=high)==(name in ref['solutions']),'Control count changed')
            if name in ref['solutions']:
                sol = g.equilibrium(base,height,lo,hi,effective,items)
                require(all(ref['solutions'][name][k]==v for k,v in sol.items()),'Changed control')
            m = upper_model(base,items,info['remainingUpperKg'],offset)
            models[base.kg,p,name] = m
            windows[name] = window(m,items,a0,a1)
        rows.append(dict(kg=base.kg,shape=p,windows=windows))
    require(len(rows)==9,'Case count')
    limits = summary(rows)
    original = path.prior.hold.reference()[:3]
    shapes = path.pitch.floor.shapes()
    with path.h.run.replay.inputs() as dirs:
        for kg in (60,90,120):
            cfg = path.h.config(dirs['reference'],kg,.001)
            cfg = dict(cfg,equipment=dict(cfg['equipment'],lower_fraction=(info['lowerKg']+PAIR)/30))
            dyn,state,eyes,_ = path.h.run.inputs.adapt(*original,cfg)
            scene = replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
            R = path.pitch.floor.frame.registration(kg)[0]
            for row in rows:
                if row['kg']!=kg:
                    continue
                p = row['shape']
                feet = np.array(shapes[p]['dense'])/1000
                for name,r in row['windows'].items():
                    m = models[kg,p,name]
                    for point in [r['start'],r['end']]:
                        if point is None:
                            continue
                        for y in LEVELS:
                            errors.append(check(m,y,point['depthMm'][str(y)],point['angle'],
                                                scene,state,eyes,feet,R))
                    bounds = limits[name]['ranges']['-100']
                    if bounds['common']:
                        z = (bounds['minMm']+bounds['maxMm'])/2
                        items = data[p]['groups'][0]
                        a = brentq(lambda a:position(m,items,a)['depthMm']['-100']-z,
                                   r['start']['angle'],r['end']['angle'],xtol=1e-14)
                        r['midpoint'] = position(m,items,a)
                        errors.append(check(m,-100,z,a,scene,state,eyes,feet,R))
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,controls=old['balanced'],pairKg=PAIR,lowerKg=14.01,upperKg=15.99,
                excludedHeavy=masses['listing'],summary=limits,rows=rows,validations=len(errors),
                largest={k:max(r[k] for r in errors) for k in ('linear','angular')},
                bodyClearance=None,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['summary'],result['validations'],result['largest'])
