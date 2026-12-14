"""Measure the timed transition from a supported stance to unloaded feet."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import timed_floor as floor

prior,path,require = floor.prior,floor.path,floor.require
read,ROOT,h = path.read,path.ROOT,path.h
OUTPUT = 'project/timed-floor.json'
STEPS = (.0005,.00025)


def sources():
    identity = prior.sources()
    require(identity==read(prior.OUTPUT)['sources'],'Changed response inputs')
    return {**identity,**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (prior.OUTPUT,'scripts/timed_floor.py','scripts/timed_transfer.py')}}


def replay(ctx,m,lengths,dt,mu):
    start,match = (lengths[k]/1000 for k in ('startMm','endMm'))
    pose = m.balance(0.)
    q = np.array([pose[k] for k in ('y','z','lower','upper')])
    v = np.zeros(4)
    work = dissipated = floor_work = added = worst = 0.
    max_force_error = max_load = max_pull = max_depth = 0.
    trace,events = [],[]
    mode = None
    for i in range(round(3/dt)+1):
        t = i*dt
        paid,speed = floor.schedule(t,start,match,.01)
        out,r = floor.advance(ctx,m,q,v,paid,speed,dt,mu)
        if i==0:
            origin = r
            require(abs(r['floor']-m.weight)<1e-4 and max(abs(out))<1e-8,'Unbalanced start')
        residual = r['energy']-origin['energy']-work+dissipated-floor_work
        worst = max(worst,abs(residual))
        max_force_error = max(max_force_error,r['forceError'])
        max_load = max(max_load,r['floor'])
        max_pull = max(max_pull,r['pull'])
        max_depth = max(max_depth,-r['gap'])
        active = [edge for edge in ('rear','front') if r[edge]>1e-5]
        status = (r['mode'],tuple(active))
        if mode!=status:
            events.append(dict(s=t,mode=r['mode'],edges=active,loadN=r['floor'],gapMm=1000*r['gap']))
            mode = status
        if i%round(.025/dt)==0:
            trace.append(dict(s=t,loadN=r['floor'],gapMm=1000*r['gap'],riseMm=1000*(r['com']-origin['com']),
                              wallN=r['wall'],weakN=r['weak'],pullN=r['pull'],takeupMm=1000*(start-paid),
                              rateMps=v[0],mode=r['mode']))
        if i==round(3/dt):
            break
        work += dt*r['power']
        dissipated += dt*r['loss']
        floor_work += r['work']
        added += max(0.,r['work'])
        q += dt*out
        v = out
    return dict(dt=dt,events=events,trace=trace,maxFloorN=max_load,maxPullN=max_pull,
                maxDepthMm=1000*max_depth,maxAccelError=max_force_error,workJ=work,lossJ=dissipated,
                floorWorkJ=floor_work,positiveFloorJ=added,deltaJ=r['energy']-origin['energy'],
                maxResidualJ=worst,finalResidualJ=residual)


def report():
    identity = sources()
    original = path.prior.hold.reference()[:3]
    shape = path.pitch.floor.shapes()['middle']
    cases = []
    with h.run.replay.inputs() as dirs:
        configs = {kg:h.config(dirs['reference'],kg,.001) for kg in (60,90,120)}
    for kg in (90,60,120):
        m = path.pitch.Model(**next(r['model'] for r in read(path.OUTPUT)['cases']
                                   if r['profile']=='middle' and r['kg']==kg))
        ctx = floor.kernel.experiment(original,configs[kg],kg,shape)
        mu = .3
        lengths = next(r['fine'] for r in read(prior.equal.line.OUTPUT)['cases']
                       if r['kg']==kg and r['profile']=='middle' and r['mu']==mu)
        runs = []
        for dt in STEPS:
            runs.append(replay(ctx,m,lengths,dt,mu))
        cases.append(dict(kg=kg,profile='middle',gearKg=30,mu=mu,runs=runs))
    require(identity==sources(),'Changed inputs')
    return dict(sources=identity,cases=cases)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
