"""Compare initial response at matched fractions on repeating and monotone paths."""
import argparse
from hashlib import sha256
import json
from math import radians
from pathlib import Path

from scripts import foot_response as kernel

equal,h,require = kernel.equal,kernel.h,kernel.require
path,slip,ROOT,read = equal.path,equal.slip,equal.ROOT,equal.read
OUTPUT = 'project/foot-response.json'
SIZES = (.01,.05,.10)


def sources():
    prior = read(equal.OUTPUT)['sources']
    def digest(k):
        return sha256((ROOT/k).read_bytes()).hexdigest()
    require(all(digest(k)==v for k,v in prior.items()),'Changed replay inputs')
    return {**prior,**{k:digest(k) for k in (
        equal.OUTPUT,'scripts/foot_response.py','scripts/response_study.py')}}


def probes(release):
    for mm in SIZES:
        for sign in (-1,1):
            yield ('z',sign*mm/1000,1)
            yield ('upper',radians(sign*mm/5),3)
        if release:
            yield ('y',mm/1000,0)


def test_pose(ctx,q,paid,mu,release):
    base,detail = kernel.response(ctx,q,paid,mu)
    require(len(base)==1 and max(abs(base[0]['acc']))<1e-7 and
            abs(base[0]['normal']-q['ground'])<1e-5 and
            abs(base[0]['horizontal']-q['horizontal'])<1e-5,'Missed reference equilibrium')
    trials = []
    for name,delta,index in probes(release):
        ans,d = kernel.response(ctx,{**q,name:q[name]+delta},paid,mu)
        choices = []
        for a in ans:
            accel = float(a['acc'][index])
            direction = 'unclear' if abs(accel)<=kernel.TOL else 'back' if accel*delta<0 else 'away'
            choices.append(dict(mode=a['mode'],direction=direction,accel=accel,
                                floorN=a['normal'],frictionN=a['horizontal'],
                                vertical=a['normalAccel'].tolist(),slipAccel=a['footAccel'] if d['edges'] else None))
        trials.append(dict(axis=name,delta=delta,choices=choices))
    return dict(paidMm=paid*1000,floorN=q['ground'],edges=detail['edges'],
                residual=float(max(abs(base[0]['acc']))),trials=trials)


def neighbours(m,cfg,ctx,mu,ref,s,dx):
    """Seek distinct static states with the same paid length near the first match."""
    goal = ref['paidMm']/1000
    f0 = ref['fraction']
    records = []
    for mm in SIZES:
        for shift in (-mm,mm):
            target = s+shift/1000
            def gap(f):
                pose = slip.fixed.balance(m,f,slip.targets(m,target))
                return equal.line.measure(m,pose,f,cfg['cable'],dx)[0]-goal
            left,right = f0-.03,f0+.03
            if gap(left)*gap(right)>0:
                records.append(dict(shiftMm=shift,status='unbracketed'))
                continue
            f = equal.brentq(gap,left,right,xtol=1e-13)
            q = slip.fixed.balance(m,f,slip.targets(m,target))
            margin = mu*q['ground']-abs(q['horizontal'])
            require(abs(slip.location(m,q)-target)<1e-9 and abs(gap(f))<1e-10,'Shifted pose drift')
            record = dict(shiftMm=shift,marginN=margin,floorN=q['ground'],fraction=f,edge=q['mode'])
            if margin<0:
                records.append(dict(record,status='friction'))
                continue
            solutions,_ = kernel.response(ctx,q,goal,mu)
            require(len(solutions)==1 and solutions[0]['mode']=='stick','Check shifted pose')
            residual = float(max(abs(solutions[0]['acc'])))
            require(residual<kernel.TOL,'Shifted equilibrium residual')
            records.append(dict(record,status='balanced',residual=residual))
    return records


def compare(m,cfg,ctx,mu,ref):
    anchor = path.pitch.floor.frame.g.a.base.trial.reference(60)['ends'][0]
    dx = anchor[0]-cfg['geometry']['left_eye_lower_local_m'][0]
    f = ref['fraction']
    # All earlier matches precede first slip. Control states are already
    # on the forward sliding boundary where position is history independent.
    require(f<ref['firstSlip'],'Match is no longer on a stationary edge')
    s = slip.location(m,m.balance(0.))
    pair = {}
    for key,t in [('earlier',f),('release',1.)]:
        q = slip.advance(m,t,mu,s)
        if t<1:
            require(q['direction']==int(mu==.1),'Unexpected contact branch')
        paid = equal.line.measure(m,q,t,cfg['cable'],dx)[0]
        goal = ref['paidMm']/1000
        if mu!=.1 or t==1:
            require(abs(paid-goal)<1e-9,'Lost length match')
            paid = goal
        else:
            require(paid>goal,'Monotone control no longer distinct')
        pair[key] = test_pose(ctx,q,paid,mu,t==1)
    if mu!=.1:
        pair['nearby'] = neighbours(m,cfg,ctx,mu,ref,s,dx)
    return dict(mu=mu,fraction=f,**pair)


def report():
    identity = sources()
    refs = {(r['kg'],r['profile'],r['mu']):r['fine'] for r in read(equal.OUTPUT)['cases']}
    controls = {(r['kg'],r['profile']):r['fine']['regimes']
                for r in read(equal.study.OUTPUT)['cases'] if r['mu']==.1}
    original = path.prior.hold.reference()[:3]
    shapes = path.pitch.floor.shapes()
    with h.run.replay.inputs() as dirs:
        configs = {k:h.config(dirs['reference'],k,.001) for k in (60,90,120)}
    cases = []
    for r in read(path.OUTPUT)['cases']:
        kg,profile = key = r['kg'],r['profile']
        m = path.pitch.Model(**r['model'])
        cfg = configs[kg]
        ctx = kernel.experiment(original,cfg,kg,shapes[profile])
        ref = refs[(*key,.3)]
        turns = controls[key]
        require(refs[(*key,.1)] is None and turns[-1][0]==1 and turns[-1][2]==1000
                and turns[-1][1]<ref['fraction']*1000,'Control history changed')
        for mu in (.1,.3,.6):
            pair = compare(m,cfg,ctx,mu,ref if mu==.1 else refs[(*key,mu)])
            require(abs(pair['fraction']-ref['fraction'])<1e-9,'Mismatched fraction')
            cases.append(dict(kg=kg,profile=profile,**pair))
    require(identity==sources(),'Inputs changed')
    return dict(sources=identity,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
