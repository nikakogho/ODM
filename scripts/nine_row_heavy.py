"""Static 120 kg short-model gate check before the revised-row motion replay."""
import argparse
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from math import hypot
from pathlib import Path

import numpy as np

from scripts import nine_row_motion_cases as motion, nine_partial as partial

frame,study,drive = motion.frame,motion.study,motion.cases.drive
pack,load = frame.depth.pack,frame.depth.load
ROOT,read,require = frame.ROOT,frame.read,frame.require
OUTPUT = 'project/nine-row-heavy.json'
KG,SHAPE,PLANE = 120,'short',155
CASES = motion.CASES
SHARE = (400-motion.K)/400


def sources():
    pin = motion.sources()
    for key in (pack.OUTPUT,'scripts/nine_partial.py','scripts/nine_expand_cases.py',
                'scripts/nine_preload.py','scripts/nine_row_heavy.py'):
        pin[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return pin


def model(case):
    cfg,base,tips,_ = study.transfer(KG,SHAPE)
    order,step = CASES[case]
    require(motion.b.inventory()['planesMm'][SHAPE]==PLANE==motion.PLANE,'Changed rear setting')
    prior = load.with_mass(base,load.brake_position(SHAPE),frame.depth.PAIR-7.)
    nominal = pack.with_pack(prior,pack.pack_position(SHAPE),pack.pack_mass())
    archived, = [r for r in read(pack.OUTPUT)['rows'] if (r['kg'],r['shape'],r['pairKg'])==
                 (KG,SHAPE,frame.depth.PAIR)]
    require(not archived['stop'] and list(nominal.upper)==archived['upper']
            and nominal.upperMass==archived['upperKg'] and nominal.gearKg==archived['gearKg']
            and abs(load.d.n.start(nominal)-archived['heelMm'])<1e-8,'Lost 120 kg reference')
    old, new = frame.rows.geometry('LDB'),frame.rows.geometry(order,step)
    delta = frame.rows.shift(new,'nominal')
    centre = tuple(c+d/nominal.upperMass for c,d in zip(nominal.upper,delta,strict=True))
    m = replace(nominal,upper=centre)
    require(m.upperMass*m.gravity*hypot(*centre)<m.spring,'Ambiguous torso solution')
    # Remove the original nine box point masses from the 30 kg model and
    # add their final masses and centres once, all about the same joint.
    weights,_ = frame.depth.inventory()
    old_weights = {'power':pack.ALLOWANCE,'brake':7./2}
    points = []
    for a,z,(w,_,_) in zip(old,new,weights,strict=True):
        require(a['key']==z['key'] and a['index']==z['index'],'Box ordering changed')
        for item,mass in [(a,-old_weights.get(a['key'],w)),(z,w)]:
            points.append((mass,(np.array(item['centre'])-[0,0,PLANE])/1000))
    before,after = np.array([0.,*base.upper]),np.array([0.,*centre])
    updated = deepcopy(cfg)
    gear,person,body = (updated[k] for k in ('equipment','person','body'))
    lower_gear = gear['mass_kg']*gear['lower_fraction']
    lower = lower_gear+person['mass_kg']*person['lower_fraction']
    require(person['mass_kg']==m.kg==KG and gear['mass_kg']==30 and m.lower==base.lower and
            abs(lower-archived['lowerKg'])<1e-9 and abs(lower+m.upperMass-KG-m.gearKg)<1e-9
            and abs(base.upperMass+sum(w for w,_ in points)-m.upperMass)<1e-9,'Mass split changed')
    np.testing.assert_allclose(body['joint_to_upper_com_local_m'],before,atol=1e-12,rtol=0)
    np.testing.assert_allclose(base.upperMass*before+sum(w*p for w,p in points),
                               m.upperMass*after,atol=1e-10,rtol=0)
    def diag(p):
        return p@p-p*p
    I = base.upperMass*(np.square(body['upper_radius_gyration_m'])+diag(before))
    I += sum(w*diag(p) for w,p in points)-m.upperMass*diag(after)
    require(np.all(I>0),'Invalid upper inertia')
    gear.update(mass_kg=m.gearKg,lower_fraction=lower_gear/m.gearKg)
    body.update(joint_to_upper_com_local_m=after.tolist(),
                upper_radius_gyration_m=np.sqrt(I/m.upperMass).tolist())
    return updated,m,tips


def line(cfg,m,q,share):
    dx = load.p.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0][0]
    dx -= cfg['geometry']['left_eye_lower_local_m'][0]
    return drive.prior.equal.line.measure(m,q,share,cfg['cable'],dx)[:2]


def states(cfg,m):
    start,paid = drive.standing(m,cfg,cfg['drive']['tail_tension_n'])
    path = list(drive.slip.solve(m,partial.MU,partial.STEPS))
    require(len(path)==201 and start['mode']=='flat','Changed static support path')
    return start,paid,path,line(cfg,m,path[-1],1.)[0]


def prepare(case):
    cfg,m,tips = model(case)
    return cfg,m,tips,states(cfg,m)[-1]


def sample(cfg,m,tips,q,share,match):
    paid,pull = line(cfg,m,q,share)
    observation = dict(paidMm=1000*paid,pullN=pull,loadN=q['ground'],
                       mode='slide' if q['direction'] else 'stick')
    # The actual target code receives no simulated foot location.
    stop = None
    try:
        study.target('pitch',m,cfg,observation)
    except study.NoEstimate as exc:
        stop = str(exc)
    position = drive.slip.location(m,q)
    checks = [partial.inverse(m,cfg,observation,position,step) for step in (.01,.005)]
    linear,angular = frame.depth.prior.validate(load.reference(),cfg,m,tips,q,share)
    return dict(lineShare=share,paidMm=paid*1000,pullN=pull,loadN=q['ground'],wallN=sum(q['rows']),
                mode=observation['mode'],stationary=not q['direction'] and q['ground']>0,
                changeMm=1000*(paid-match),pitch=checks,targetStop=stop,
                finalEstimateMm=observation.get('estimateMm'),linear=linear,angular=angular)


def row(case):
    cfg,m,tips = model(case)
    order,step = CASES[case]
    result = dict(case=case,order=order,stepMm=step,planeMm=PLANE,gearKg=m.gearKg,
                  upper=m.upper,upperKg=m.upperMass,lowerKg=KG+m.gearKg-m.upperMass,
                  upperInertia=(m.upperMass*np.square(cfg['body']['upper_radius_gyration_m'])).tolist(),
                  heelMm=load.d.n.start(m),start=None,full=None,outbound=None,reverse=None,
                  matchM=None,referenceM=None,stop=None)
    if result['heelMm']<=0:
        return dict(result,stop='no flat start')
    try:
        start,paid,path,match = states(cfg,m)
    except ValueError as exc:
        if 'different signs' not in str(exc):
            raise
        return dict(result,stop='static root not bracketed')
    f = 1-start['ground']/m.weight
    linear,angular = frame.depth.prior.validate(load.reference(),cfg,m,tips,start,f)
    result.update(start=dict(paidMm=paid*1000,pullN=cfg['drive']['tail_tension_n'],
                             loadN=start['ground'],mode=start['mode'],linear=linear,angular=angular),
                  matchM=match,full=sample(cfg,m,tips,path[-1],1.,match))
    require(SHARE==.995 and path[-1]['ground']==0.,'Changed support reference')
    result['outbound'] = sample(cfg,m,tips,path[-2],SHARE,match)
    try:
        q = drive.slip.advance(m,SHARE,partial.MU,path[-1]['s'])
    except ValueError as exc:
        if 'different signs' not in str(exc):
            raise
        return dict(result,stop='reverse root not bracketed')
    reverse = sample(cfg,m,tips,q,SHARE,match)
    reference = reverse['paidMm']/1000
    target = motion.experiment.targets((cfg,m,tips,match))[motion.K]
    require(target['referenceM']==reference and target['mode']==reverse['mode']
            and target['groundN']==reverse['loadN'],'Changed moving reference')
    return dict(result,reverse=reverse,referenceM=reference,stop=reverse['targetStop'])


def report():
    pin = sources()
    rows = [row(case) for case in CASES]
    require(pin==sources(),'Changed preflight inputs')
    return dict(sources=pin,kg=KG,shape=SHAPE,rows=rows,friction=partial.MU,steps=partial.STEPS,
                scope='Static reverse step from full line support to 99.5 percent. The outward '
                      'sample at that same share and the unloaded floor at full support are controls. '
                      'A stationary equilibrium cannot establish contact during motion.',
                loadedMotion=None,frameClearance=None,physicalFit=None,pricedDrive=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,allow_nan=False,indent=2)
        stream.write('\n')
