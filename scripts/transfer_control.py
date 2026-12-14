"""Matched prescribed-length control for the pre-tensioned virtual drive comparison."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import drive_transfer as study

drive,timed,require = study.drive,study.timed,study.require
ROOT,read = timed.ROOT,timed.read
OUTPUT = 'project/transfer-control.json'


def sources():
    identity = study.sources()
    return {**identity,**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (study.OUTPUT,'scripts/transfer_control.py')}}


def control(ctx,m,cfg,dt,goal):
    pose,start = drive.standing(m,cfg,cfg['drive']['tail_tension_n'])
    q = np.array([pose[k] for k in ('y','z','lower','upper')])
    v = np.zeros(4)
    trace,events = [],[]
    mode = None
    residual = energy = worst = 0.
    for i in range(round(3/dt)+1):
        t = i*dt
        paid,rate = drive.floor.schedule(t,start,goal,.01)
        out,r = drive.floor.advance(ctx,m,q,v,paid,rate,dt,.3)
        if i==0:
            origin = r
            require(abs(r['pull']-cfg['drive']['tail_tension_n'])<1e-6 and max(abs(out))<1e-8,'Start')
        residual = r['energy']-origin['energy']-energy
        worst = max(worst,abs(residual))
        if mode!=r['mode']:
            mode = r['mode']
            events.append(dict(s=t,mode=mode))
        if i%round(.025/dt)==0:
            trace.append(dict(s=t,loadN=r['floor'],gapMm=r['gap']*1000,wallN=r['wall'],pullN=r['pull'],
                              requestMm=(start-paid)*1000,mode=mode))
        energy += dt*(r['power']-r['loss'])+r['work']
        q += dt*out
        v = out
    return dict(dt=dt,startMm=start*1000,events=events,trace=trace,maxResidualJ=worst)


def report():
    kg = 90
    profile = 'middle'
    original = timed.path.prior.hold.reference()[:3]
    shape = timed.path.pitch.floor.shapes()[profile]
    m = timed.path.pitch.Model(**next(r['model'] for r in read(timed.path.OUTPUT)['cases']
                                     if r['kg']==kg and r['profile']==profile))
    with timed.h.run.replay.inputs() as dirs:
        cfg = timed.h.config(dirs['reference'],kg,.001)
    goal = next(r['fine']['endMm'] for r in read(timed.prior.equal.line.OUTPUT)['cases']
                if r['kg']==kg and r['profile']==profile and r['mu']==.3)/1000
    identity = study.sources()
    runs = []
    for dt in timed.STEPS:
        ctx = timed.floor.kernel.experiment(original,cfg,kg,shape)
        runs.append(control(ctx,m,cfg,dt,goal))
    require(identity==read(study.OUTPUT)['sources']==study.sources(),'Changed drive inputs')
    for r in read(study.OUTPUT)['runs']:
        c = next(k for k in runs if k['dt']==r['dt'])
        require(c['startMm']==r['startMm'] and all(x['s']==y['s'] and x['requestMm']==y['requestMm']
            for x,y in zip(c['trace'],r['trace'])),'Different length request')
    return dict(sources=sources(),kg=kg,profile=profile,gearKg=30,mu=.3,runs=runs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,indent=2,allow_nan=False)
        stream.write('\n')
