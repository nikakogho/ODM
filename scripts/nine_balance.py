"""Compare virtual box positions at the last floor contact, using the 30 kg static model."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import cos, sin, radians, degrees, hypot
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from scripts import layout_split as split, nine_regression as replay

path = split.path
ROOT,read,require = path.ROOT,path.read,path.require
OUTPUT = 'project/nine-balance.json'
MIN_SHARE = .1


def sources():
    control = read(path.OUTPUT)['sources']
    placement = read(replay.OUTPUT)['sources']
    require(placement==replay.sources() and control==path.sources(),'Changed inputs')
    files = [path.OUTPUT,replay.OUTPUT,'scripts/nine_balance.py']
    return {**control,**placement,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def inventory():
    saved = read('project/nine-boxes.json')
    shift = read('project/nine-shift.json')
    mass = saved['massCases']
    gear = read('project/harness-room.json')['carriedKg']
    ledger = read(split.OUTPUT)['ledger']
    kg = mass['catalogue']['boxedAllowanceKg']
    lower = ledger['layouts']['prior']
    left = round(30-lower-kg,8)
    require(kg==19.3 and lower==7.01 and left==3.69 and
            abs(left-ledger['frameKg']-mass['catalogue']['upperRoomKg'])<1e-8 and
            mass['listing']['beforeHarnessKg']>30,'Changed mass split')
    prior = read('project/packed-layout.json')['rows'][0]['items']
    weights = {x['key']:x['kg'][0] for x in prior if x['key'] in ('controller','other')}
    weights.update(brake=mass['catalogue']['brakePairKg']/2,drive=gear['drivePair']/2,
                   power=gear['power'],limiter=gear['limiterPair']/2)
    result = {}
    for key,layout in saved['layouts'].items():
        w = [weights[v['key']] for v in layout['items']]
        centre = np.average([v['centre'] for v in layout['items']],axis=0,weights=w)
        move = shift['layouts'][key]['back10']
        require(abs(sum(w)-kg)<1e-9 and (move['upMm'],move['backMm'])==(0,10) and
                round(-centre[2],4)==layout['centreBehindPlaneMm']['catalogue'],'Changed boxes')
        result[key] = dict(xMm=centre[0],heightMm=centre[1],behindMm=-centre[2])
    return dict(boxKg=kg,remainingUpperKg=left,lowerKg=lower,frameKg=ledger['frameKg'],
                excludedBeforeHarnessKg=mass['listing']['beforeHarnessKg'],layouts=result,
                planesMm={k:v+10 for k,v in saved['planesMm'].items()})


def geometry(base,info,shape,key):
    # In the joint-aligned replay torso-local drawing axes are upper-local.
    # The foot vertices use a separate lower-frame registration.
    kg,extra = info['boxKg'],info['remainingUpperKg']
    upper = base.upperMass
    require(abs(upper-kg-extra-.45*base.kg)<1e-8 and list(base.upper)==[.28,0.],
            'Changed person or equipment centre')
    box = info['layouts'][key]
    rear = info['planesMm'][shape]+box['behindMm']
    height = (base.upper[0]*(upper-kg)+kg*box['heightMm']/1000)/upper
    return height,rear


def edge(angle,model):
    return int(angle>=model.flat)


def reference(base,a):
    # At full vertical line support the wall forces do not depend on upper pitch.
    # A vertical centred upper segment has zero local gravity moment.
    return base.solve(a,1.,edge(a,base),upper=0.)


def share(q):
    return min(q['rows'])/sum(q['rows'])


def window(base):
    def margin(a):
        return share(reference(base,a))-MIN_SHARE
    lo,hi = base.flat-radians(2),base.flat+radians(2)
    require(margin(lo)<0<margin(base.flat) and margin(hi)<0,'Unbracketed load split')
    return brentq(margin,lo,base.flat,xtol=1e-14),brentq(margin,base.flat,hi,xtol=1e-14)


def contact_window(base):
    # Use signed compression so the transition to zero force is a single root.
    def overlap(a):
        z = reference(base,a)['z']
        return min(z+path.pitch.turn(v,a)[1]-base.wall for v in base.tips)
    half = radians(2)
    require(overlap(base.flat)>0 and max(overlap(base.flat+s*half) for s in (-1,1))<0,
            'Unbracketed wall release')
    return tuple(brentq(overlap,*sorted([base.flat,base.flat+s*half]),xtol=1e-14) for s in (-1,1))


def boundary(base,a,height,kg):
    # Invert the whole-body pitch equation first, then the upper spring equation.
    torque = -reference(base,a)['pitch']
    b = a+torque/base.spring
    if abs(a-b)>=base.limit:
        return None
    require(cos(b)>0,'Check torso angle')
    z = (torque/(base.upperMass*base.gravity)-height*sin(b))/cos(b)
    return -1000*z*base.upperMass/kg


def placed(base,height,rear,kg):
    centre = (height,-.001*rear*kg/base.upperMass)
    require(base.upperMass*base.gravity*hypot(*centre)<base.spring,'Check torso roots')
    return replace(base,upper=centre)


def kernel(scene,model):
    a = scene.i21.a5b
    body = replace(a.body,joint_to_upper_com_local_m=(0.,*model.upper))
    return replace(scene,i21=replace(scene.i21,a5b=replace(a,body=body)))


def assess(base,shape,info,key,angles,extended,validate):
    kg = info['boxKg']
    height,rear = geometry(base,info,shape,key)
    trial = [boundary(base,a,height,kg) for a in angles]
    depths = [v for v in trial if v is not None]
    require(depths and depths==trial[:len(depths)],'Check angular domain')
    require(max(depths)==depths[0] and all(x>y for x,y in zip(depths,depths[1:])),
            'Reconsider limiting position')
    limit = depths[0]
    candidate = placed(base,height,limit,kg)
    q = candidate.solve(angles[0],1.,0)
    require(abs(q['pitch'])<1e-8 and abs(share(q)-MIN_SHARE)<1e-9,'Inverse failed')
    residuals = validate(candidate,q)
    relaxed = boundary(base,extended[0],height,kg)
    require(relaxed is not None and relaxed>=limit,'Check rear offset at release')
    scenarios = {}
    for name,extra in [('centred',0),('rear',info['planesMm'][shape]),('forward',-info['planesMm'][shape])]:
        # Moving the other upper mass at constant height changes only its first moment.
        effective = rear+extra*info['remainingUpperKg']/kg
        actual = placed(base,height,effective,kg)
        errors = [actual.solve(a,1.,edge(a,base))['pitch'] for a in angles]
        outer = [actual.solve(a,1.,edge(a,base))['pitch'] for a in extended]
        require(all(x>y for v in (errors,outer) for x,y in zip(v,v[1:])),'Check pitch sweep')
        scenarios[name] = dict(extraRearMm=extra,equivalentRearMm=effective,
                               pitchNm=[errors[0],errors[-1]],throughReleaseNm=[outer[0],outer[-1]],
                               bracketed=bool(errors[0]>=0>=errors[-1]))
    return dict(boxRearMm=rear,upperHeightMm=1000*height,limitRearMm=limit,
                gapMm=rear-limit,releaseRearMm=relaxed,inverseExcluded=len(trial)-len(depths),
                scenarios=scenarios,checkLinear=residuals[0],checkAngular=residuals[1])


def case(ref,scene,state,eyes,feet,info):
    kg,name = ref['kg'],ref['profile']
    base = path.pitch.Model(**ref['model'])
    R = path.pitch.floor.frame.registration(kg)[0]
    def validate(model,q):
        return path.validate(kernel(scene,model),state,eyes,feet,R,q,1.)
    require(abs(scene.i21.a5b.body.upper_mass_kg-base.upperMass)<1e-9 and
            tuple(scene.i21.a5b.body.joint_to_upper_com_local_m)==(0.,*base.upper),'Changed kernel')
    states = [base.balance(i/path.STEPS) for i in range(path.STEPS+1)]
    rows = [path.record(base,q,i) for i,q in enumerate(states)]
    require(path.summarize(rows)==ref['summary'] and all(rows[r['i']]==r for r in ref['samples']),
            'Changed centred trajectory')
    validate(base,states[-1])
    lo,hi = window(base)
    angles = np.linspace(lo,hi,401).tolist()
    require(all(share(reference(base,a))>=MIN_SHARE-1e-9 for a in angles),'Lost contact')
    # Include the flat-foot switch explicitly alongside both endpoints.
    angles = sorted(set(angles+[base.flat]))
    start,end = contact_window(base)
    require(start<lo<hi<end,'Lost contact boundary')
    extended = sorted(set(np.linspace(start,end,801).tolist()+[base.flat]))
    require(max(share(reference(base,a)) for a in (start,end))<1e-8 and
            all(share(reference(base,a))>0 for a in extended[1:-1]),'Check wall release')
    results = {k:assess(base,name,info,k,angles,extended,validate) for k in info['layouts']}
    return dict(kg=kg,profile=name,controlShare=share(states[-1]),
                intervalDeg=[degrees(a-base.flat) for a in (lo,hi)],angles=len(angles),
                contactDeg=[degrees(a-base.flat) for a in (start,end)],contactAngles=len(extended),
                layouts=results)


def report():
    pin = sources()
    info = inventory()
    shapes = path.pitch.floor.shapes()
    original = path.prior.hold.reference()[:3]
    rows = []
    with path.h.run.replay.inputs() as dirs:
        for kg in (60,90,120):
            cfg = path.h.config(dirs['reference'],kg,.001)
            dyn,state,eyes,_ = path.h.run.inputs.adapt(*original,cfg)
            scene = replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
            for ref in read(path.OUTPUT)['cases']:
                if ref['kg']==kg:
                    feet = np.array(shapes[ref['profile']]['dense'])/1000
                    rows.append(case(ref,scene,state,eyes,feet,info))
    require(len(rows)==9 and pin==sources(),'Changed controls')
    return dict(sources=pin,inventory=info,cases=rows,minShare=MIN_SHARE,steps=400,contactSteps=800,
                loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    text = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(text+'\n')
