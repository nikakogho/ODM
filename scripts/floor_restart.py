"""Capture a local, unoccupied 20 second interruption state without changing the replay."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import floor_interrupt_cases as cases

EVENT = 20
PLAN,require,read,ROOT = cases.PLAN,cases.require,cases.read,cases.ROOT
REFERENCE = 'project/floor-interrupt.json'


def sources():
    return {**cases.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in (REFERENCE,'scripts/floor_restart.py','scripts/timed_floor.py',
                      'scripts/floor_return.py','scripts/continuous_climb.py',
                      'simulation/src/odm_sim/stage09b3_changed_geometry_motion_3d.py')}}


def reference():
    old = read(REFERENCE)
    require(old['plan']==PLAN,'Changed interruption')
    row, = [r for r in old['rows'] if r['eventS']==EVENT]
    return row


def capture(folder):
    pin = sources()
    baseline = reference()
    folder.mkdir()
    advance = cases.study.floor.advance
    tick = -1
    saved = {}
    prior = None
    origin = work = losses = floor = 0.
    errors = []

    def observe(ctx,m,q,v,paid,speed,dt,mu):
        nonlocal tick,prior,origin,work,losses,floor
        tick += 1
        out,r = advance(ctx,m,q,v,paid,speed,dt,mu)
        if prior is None:
            origin = r['energy']
        else:
            old,length,payout = prior
            work += 2*old['pull']*(length-paid)+dt*(old['power']+2*old['pull']*payout)
            losses += dt*old['loss']
            floor += old['work']
        prior = r,paid,speed
        if tick==round(EVENT/dt):
            state = ctx[1]
            saved.update(axis=asdict(state.axes['left']),bus=state.bus_voltage_v,
                         soc=state.battery_soc,q=q.tolist(),v=v.tolist(),paid=paid,mu=mu,
                         origin=origin,work=work,loss=losses,floor=floor)
        if saved:
            errors.append(r['energy']-origin-work+losses-floor)
        return out,r

    with patch.object(cases.study.floor,'advance',observe):
        cases.run((folder,EVENT,cases.sources()))
    with np.load(folder/f'{EVENT}.npz',allow_pickle=False) as data:
        require(sha256(data['trace'].tobytes()).hexdigest()==baseline['traceHash']
                and len(errors)==len(data['trace']) and pin==sources(),'Changed reference trace')
    with (folder/'state.json').open('x',encoding='utf8') as stream:
        json.dump(dict(snapshot=saved,errors=errors,sources=pin),stream,allow_nan=False)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',required=True,type=Path)
    capture(parser.parse_args().folder)
