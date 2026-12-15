"""Replay an interrupted virtual approach and compare response times at 21 seconds."""
import argparse
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import floor_ramp as ramp

pair = ramp.cases
line = pair.line
base = line.cases
DT,EVENT = ramp.DT,21
PLAN = dict(ramp.PLAN,events=[EVENT])
require,read = ramp.require,ramp.read


def sources():
    pin = ramp.sources()
    require(read(ramp.OUTPUT)['sources']==pin,'Changed earlier comparison')
    return {**pin,**{k:sha256((pair.ROOT/k).read_bytes()).hexdigest()
            for k in (ramp.OUTPUT,'scripts/late_floor_cases.py')}}


def approach(folder):
    step = base.study.floor.advance
    tick = -1
    start = round(EVENT/DT)
    saved = {}
    context = None
    prior = None
    origin = work = losses = floor = 0.
    errors = []

    def observe(ctx,m,q,v,paid,speed,dt,mu):
        nonlocal tick,context,prior,origin,work,losses,floor
        tick += 1
        out,r = step(ctx,m,q,v,paid,speed,dt,mu)
        if prior is None:
            origin = r['energy']
        else:
            old,length,payout = prior
            work += 2*old['pull']*(length-paid)+dt*(old['power']+2*old['pull']*payout)
            losses += dt*old['loss']
            floor += old['work']
        prior = r,paid,speed
        if tick==start:
            scene,state,ports,local = ctx
            context = (scene,deepcopy(state),ports,local),m
            saved.update(axis=asdict(state.axes['left']),bus=state.bus_voltage_v,
                         soc=state.battery_soc,q=q.tolist(),v=v.tolist(),paid=paid,mu=mu,
                         origin=origin,work=work,loss=losses,floor=floor)
        if tick>=start:
            errors.append(r['energy']-origin-work+losses-floor)
        return out,r

    with patch.object(base,'PLAN',PLAN),patch.object(base.study.floor,'advance',observe):
        base.run((folder,EVENT,base.sources()))
    with np.load(folder/f'{EVENT}.npz',allow_pickle=False) as archive:
        control = json.loads(str(archive['record']))
        require(control['prefix']==211 and control['result']['prefixChecked']==481
                and control['event']==EVENT and control['plan']==PLAN
                and control['traceHash']==sha256(archive['trace'].tobytes()).hexdigest(),
                'Incorrect reference')
    return context,saved,control,np.array(errors)


def generate(folder):
    hashes = {}
    pin = sources()
    folder.mkdir()
    (ctx,m),snapshot,control,errors = approach(folder)
    raw = json.dumps(snapshot,allow_nan=False,sort_keys=True).encode()
    (folder/'snapshot.json').write_bytes(raw)
    for label,seconds in pair.RAMPS.items():
        with patch.object(line,'EVENT',EVENT),patch.object(pair,'PLAN',PLAN):
            summary,trace,body,drive = pair.run(ctx,m,snapshot,seconds)
        if label=='original':
            require(summary['traceHash']==control['traceHash'] and summary['stop']==control['result']['stop']
                    and errors.shape==body.shape and max(abs(body-errors))<1e-8,'Restart mismatch')
            difference = max(abs(body-errors))
        print(label,summary['stop'],summary['end'],summary['peak'],max(abs(drive)),flush=True)
        path = folder/(label+'.npz')
        with path.open('xb') as f:
            np.savez_compressed(f,trace=trace,body=body,drive=drive,columns=base.COLUMNS,
                                summary=json.dumps(summary,allow_nan=False))
        hashes[label] = sha256(path.read_bytes()).hexdigest()
    require(pin==sources(),'Source drift')
    with (folder/'manifest.json').open('x',encoding='utf8') as f:
        json.dump(dict(sources=pin,stateHash=sha256(raw).hexdigest(),hashes=hashes,ramps=pair.RAMPS,
                       restartDifferenceJ=difference,control=control),f,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
