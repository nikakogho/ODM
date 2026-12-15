"""Transfer the revised frame and compare inferred vs actual virtual foot positions."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_warning as prev, nine_infer as inv

b,require,prior,f = prev.b,prev.require,prev.prior,prev.f
cases = prior.cases
s,r = cases.s,cases.r
PAIRS = ((60,'tall'),(90,'middle'))
STEPS = (.00025,.0005)
CONTROL = (120,'short',.0005,1.9)


def sources():
    pin = prev.sources()
    require(pin==b.read(prev.OUTPUT)['sources'],'Changed baseline')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (prev.OUTPUT,'scripts/nine_expand_cases.py')}}


def transfer(kg,name):
    # The archived transfer uses one literal mass in addition to its case key.
    original = f.p.h.config
    def config(folder,old,step):
        require(old==120 and step==f.h.STEP,'Unexpected config request')
        return original(folder,kg,step)
    with patch.object(cases,'KEY',(kg,name,1.9)),patch.object(f.p.h,'config',config):
        cfg,m,tips,match = cases.transfer()
    require(cfg['person']['mass_kg']==m.kg==kg and cfg['equipment']['mass_kg']==30,'Mass')
    return cfg,m,tips,match


class NoEstimate(Exception):
    pass


def target(method,m,cfg,obs):
    if obs['mode']!='stick' or obs['loadN']<=0:
        raise NoEstimate('No stationary contact')
    reading = {k:obs[k] for k in ('paidMm','pullN','loadN')}
    obs['roots'] = inv.estimate(m,cfg,reading)['pitch']
    choices = inv.feasible(obs['roots'])
    if method=='pitch':
        if len(choices)!=1 or choices[0]['wallN']<=0:
            raise NoEstimate('No unique position with positive wall pressure')
        pos = choices[0]['positionM']
    else:
        require(method=='exact','Unknown method')
        pos = obs['location']
    obs['usedM'] = pos
    obs['targets'] = [dict(t,rowsLoaded=int(t['rowsLoaded'])) for t in s.solve(m,cfg,pos)]
    good = [x for x in obs['targets'] if not x['reasons']]
    if len(good)!=1:
        raise NoEstimate('No unique final equilibrium')
    obs['estimateMm'] = good[0]['paidMm']


def experiment(job,method,setup):
    kg,name,dt,_ = job
    cfg,m,tips,match = setup
    # The legacy 90/middle label checks a different frame. Use a fresh
    # reference for this frame, as for the two outer shapes.
    profile = 'revised-middle' if name=='middle' else name
    original = f.p.prior.hold.reference()[:3]
    feet = f.p.pitch.floor.shapes()[name]
    def initial(k,label):
        require((kg,profile)==(k,label),'Unexpected model')
        ctx = r.floor.kernel.experiment(original,cfg,k,feet)
        require(abs(ctx[0].i21.a5b.body.upper_mass_kg-m.upperMass)<1e-9,'Mass mismatch')
        return ctx,m,cfg,match
    old = r.climb.schedule
    def outward(t,start,match):
        return old(t+.5 if 1.<t<2.5 else t,start,match)
    with patch.object(r.climb,'initial',initial),patch.object(f.p,'read_tips',lambda:tips), \
         patch.object(r.climb,'schedule',outward):
        up = r.climb.run((kg,profile,dt))
        obs = {}
        data = dict(job=job,method=method,ascent=up,trip=None,observed=obs)
        if up['stop'] or up['end']!=12:
            return data
        def reference(key):
            require(key==(r.climb.OUTPUT if kg==90 else r.previous.OUTPUT),'Unexpected prefix')
            return dict(runs=[up])
        advance = r.floor.advance
        tick = 0
        pause = []
        def observe(ctx,model,q,v,paid,speed,step,mu):
            nonlocal tick
            out,values = advance(ctx,model,q,v,paid,speed,step,mu)
            if tick==round(22/dt):
                require(model==m and step==dt and mu==.3,'Unexpected reading')
                edge = 'front' if q[2]>m.flat else 'rear'
                loc = s.slip.location(m,dict(lower=q[2],z=q[1],mode=edge))
                obs.update(paidMm=1000*paid,pullN=values['pull'],loadN=values['floor'],
                           mode=values['mode'],pivot=edge,location=loc)
                target(method,m,cfg,obs)
            if tick>=round(23/dt):
                pause.append((values['pull'],values['floor'],values['wall'],speed))
            tick += 1
            return out,values
        def schedule(t,start,match):
            if t<=12:
                return outward(t,start,match)
            if t<=22:
                length,rate = old(max(0.,23.-t),start,match)
                return length,-rate
            return f.old.study.finish(t,match,obs['estimateMm']*.001)
        with patch.object(r,'read',reference),patch.object(r,'schedule',schedule), \
             patch.object(r.floor,'advance',observe):
            try:
                trip = f.old.study.checks.run((kg,profile,dt))
            except NoEstimate as exc:
                data['noEstimate'] = str(exc)
                return data
    start = trip['trace'][0]['loadN']
    trip.update(method=method,initialLoadN=start,pause=None)
    if pause:
        trip['pause'] = dict(count=len(pause),minPullN=min(x[0] for x in pause),
            maxPullN=max(x[0] for x in pause),maxLoadErrorN=max(abs(x[1]-start) for x in pause),
            maxSpeed=max(abs(x[3]) for x in pause),minWallN=min(x[2] for x in pause))
    data['trip'] = trip
    return data


def execute(payload):
    folder,job,method,setup = payload
    data = experiment(job,method,setup)
    with f.filename(folder/method,job).open('x',encoding='utf8') as out:
        out.write(json.dumps(data,allow_nan=False))
    end = data['trip'] or data['ascent']
    print(job,method,end['end'],data.get('noEstimate') or end['stop'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    folder = parser.parse_args().folder
    pin = sources()
    folder.mkdir()
    for method in ('pitch','exact'):
        (folder/method).mkdir()
    setups = {(kg,name):transfer(kg,name) for kg,name in PAIRS}
    jobs = [(folder,(kg,name,dt,1.9),method,setup) for dt in STEPS
            for (kg,name),setup in setups.items() for method in ('pitch','exact')]
    jobs.append((folder,CONTROL,'pitch',cases.transfer()))
    with ProcessPoolExecutor(max_workers=len(jobs)) as pool:
        list(pool.map(execute,jobs,timeout=600))
    require(pin==sources(),'Changed inputs')
    (folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
