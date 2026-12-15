"""Replay a single half step refinement with observed line and body work, no hardware."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import floor_refine_control as control

PLAN,ROOT,cases,read,require = control.PLAN,control.ROOT,control.cases,control.read,control.require
prior = control.previous
FINE = 'project/lower-stop-fine.json'
FIELDS = ('totalJ','lineJ','otherJ','curvatureJ','rateJ','stiffnessJ','clampJ')


def sources():
    return {**control.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in
            (FINE,'scripts/floor_refine_cases.py')}}


def inputs(folder):
    meta = read(folder/'control.json')
    require(meta['plan']==PLAN and meta['sources']==control.sources() and
            all(sha256((folder/k).read_bytes()).hexdigest()==v for k,v in meta['hashes'].items()),
            'Different control')
    return read(folder/'ascent.json'),read(folder/'active.json')


@contextmanager
def references(folder,*,running=False):
    up,down = inputs(folder)
    fine = read(FINE)
    require(fine['gridAgreement'] and fine['row']['dt']==PLAN['step'] and
            fine['limitNm']==PLAN['capNm'],'Missing corresponding fine response')

    # Adapt the separately archived fine response to the two fields read by the original case.
    def load(k):
        if k==cases.active.OUTPUT:
            return dict(runs=[down])
        if k=='project/lower-stop.json':
            return dict(intervention=fine['row'],rows=[dict(limitNm=fine['limitNm'])])
        return read(k)

    with control.replace_ascent(up),patch.object(cases,'PLAN',PLAN),patch.object(prior,'PLAN',PLAN), \
            patch.object(prior,'read',load):
        if running:
            with patch.object(cases,'read',load):
                yield
        else:
            yield


def run(job):
    folder,event,pin = job
    dt = PLAN['step']
    advance = cases.study.floor.advance
    line_state = cases.PhysicsPorts.line_state
    ledger = []
    lines = {}
    previous = None
    origin = work = losses = floor = 0.
    line_error = curvature = rate_error = stiffness = clamp = 0.

    def line(ports,s,side,state,runtime):
        result = line_state(ports,s,side,state,runtime)
        lines[side] = result
        return result

    def observe(ctx,m,q,v,paid,speed,step,mu):
        nonlocal previous,origin,work,losses,floor,line_error,curvature,rate_error,stiffness,clamp
        lines.clear()
        out,r = advance(ctx,m,q,v,paid,speed,step,mu)
        require(set(lines)=={'left','right'} and step==dt,'Missing observed line')
        if previous is None:
            origin = r['energy']
        else:
            old,length,payout,old_lines = previous
            dl = paid-length
            work += -2*old['pull']*dl+dt*(old['power']+2*old['pull']*payout)
            losses += dt*old['loss']
            floor += old['work']
            for side,x in old_lines.items():
                y = lines[side]
                p,z = x['energy_port'],y['energy_port']
                dx = y['chord']-x['chord']-dl
                change = z['stored_energy_j']-p['stored_energy_j']
                line_error += (change-x['tension']*dx+
                               dt*(p['damping_power_w']-p['material_flux_power_w']))
                # Expand the same difference around the initial elastic force.
                e,k = p['extension_m'],p['stiffness_n_per_m']
                end = z['extension_m']
                curvature += .5*k*(end-e)**2
                stiffness += .5*(z['stiffness_n_per_m']-k)*end**2-dt*p['material_flux_power_w']
                rate_error += p['damping_power_w']*dt-(x['tension']-k*e)*dx
                clamp += k*e*(end-e-dx)
        total = r['energy']-origin-work+losses-floor
        ledger.append((total,line_error,total-line_error,curvature,rate_error,stiffness,clamp))
        previous = r,paid,speed,dict(lines)
        return out,r

    with references(folder,running=True),patch.object(cases.PhysicsPorts,'line_state',line), \
            patch.object(cases.study.floor,'advance',observe):
        cases.run(job)
    with (folder/(str(event)+'-work.npz')).open('xb') as fp:
        np.savez_compressed(fp,values=np.asarray(ledger),fields=FIELDS)


def generate(folder):
    pin = sources()
    inputs(folder)
    with ProcessPoolExecutor(max_workers=2) as pool:
        list(pool.map(run,[(folder,e,cases.sources()) for e in PLAN['events']],timeout=660))
    require(pin==sources(),'Changed inputs')
    control.archive(folder/'manifest.json',pin)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    generate(parser.parse_args().folder)
