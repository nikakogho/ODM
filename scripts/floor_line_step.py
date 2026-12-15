"""Trial discrete cable work on a symmetric virtual floor return. No hardware."""
from copy import deepcopy
from math import sin
from unittest.mock import patch

import numpy as np

from scripts import floor_restart as restart

cases,require = restart.cases,restart.require
floor = cases.study.floor
DT = restart.PLAN['step']
SIDES = ('left','right')


def law(start,end,dx):
    """Secant of unilateral spring energy plus damping on the taut fraction."""
    a,b = start['extension_m'],end['extension_m']
    k,h = start['stiffness_n_per_m'],end['stiffness_n_per_m']
    # Split the product k*e^2 symmetrically between extension and stiffness.
    fraction = 1. if min(a,b)>0 else ((b-a)/dx if dx else 0.)
    require(-1e-8<=fraction<=1+1e-8,'Invalid extension fraction')
    elastic = .25*(k+h)*(a+b)*fraction
    damp = .5*(start['damping_n_s_per_m']+end['damping_n_s_per_m'])
    pull = max(0.,elastic+fraction*damp*dx/DT)
    loss = (pull-elastic)*dx
    flux = .25*(h-k)*(a*a+b*b)
    change = end['stored_energy_j']-start['stored_energy_j']
    require(loss>=-1e-12 and abs(change-pull*dx+loss-flux)<1e-9,'Cable work mismatch')
    return pull,loss,flux


def gradient(a,b,eye,q,next_q):
    """Return generalized force per unit pull for the actual endpoint displacement."""
    require(a['attachment']==b['attachment'],'Moving attachment')
    V = floor.V
    direction = V.scale(V.add(V.sub(a['attachment'],a['fairlead']),
                              V.sub(b['attachment'],b['fairlead'])),1/(a['chord']+b['chord']))
    # The secant of a rotated lever equals its midpoint derivative times sinc.
    half = (next_q[2]-q[2])/2
    arm = V.rotate(floor.path.quaternion(q[2]+half),eye)
    torque = V.scale(V.cross(arm,direction),sin(half)/half if half else 1.)
    return np.array([*direction,*torque])


def body(ctx,m,q,v,paid,speed,mu,loads=None):
    # Keep instantaneous tension and stored energy available for the stopping
    # checks. Only the trial body derivative uses the discrete force and moment.
    raw = {}
    original = cases.PhysicsPorts.line_state

    def apply(ports,s,side,state,runtime):
        line = original(ports,s,side,state,runtime)
        raw[side] = line
        if loads is None:
            return line
        f = loads[side]
        return dict(line,lower_force=tuple(f[:3]),lower_torque=tuple(f[3:]))

    with patch.object(cases.PhysicsPorts,'line_state',apply):
        out,r = floor.advance(ctx,m,q,v,paid,speed,DT,mu)
    require(len(raw)==2 and abs(raw['left']['tension']-raw['right']['tension'])<1e-7,
            'Shared drive requires symmetry')
    return out,r,raw


def drive(ctx,axis,pull,capacity):
    scene,state,ports,_ = ctx
    d = scene.i21.a5b.drive
    new = deepcopy(axis)
    diag = ports.axis_update(scene,new,pull,capacity/d.brake_output_torque_n_m,state.bus_voltage_v,DT)
    return new,diag,d.capstan_radius_m*diag['energy_port']['angle_rad']


def coupled(ctx,m,q,v,paid,speed,mu,axis,capacity,initial):
    """Solve the body, floor and shaft together. Trial axis states are discarded."""
    radius = ctx[0].i21.a5b.drive.capstan_radius_m
    out,r,lines = initial
    pull = float(r['pull'])
    loads = None
    for iteration in range(1,21):
        if loads is not None:
            out,r,_ = body(ctx,m,q,v,paid,speed,mu,loads)
        new,diag,travel = drive(ctx,axis,pull,capacity)
        end_q = q+DT*out
        _,_,end = body(ctx,m,end_q,out,paid-travel,-radius*new.omega_rad_per_s,mu)
        proposed = {}
        tensions = []
        flux = loss = mismatch = 0.
        for side,eye in zip(SIDES,ctx[2].eyes,strict=True):
            a,b = lines[side],end[side]
            dc = b['chord']-a['chord']
            p,z = a['energy_port'],b['energy_port']
            t,d,f = law(p,z,dc+travel)
            tensions.append(t)
            proposed[side] = t*gradient(a,b,eye,q,end_q)
            # Replace only the line terms. All other losses are left intact.
            flux += f
            loss += d-DT*p['damping_power_w']
            if loads is not None:
                force = loads[side]
                work = force[[1,2,3]]@(end_q-q)[:3]
                mismatch += abs(z['stored_energy_j']-p['stored_energy_j']+work-pull*travel+d-f)
        target = sum(tensions)/2
        require(abs(tensions[0]-tensions[1])<1e-7,'Line forces diverged')
        if loads is not None:
            error = max(abs(target-pull),*(float(max(abs(proposed[s]-loads[s]))) for s in SIDES))
            if error<1e-7 and mismatch<1e-10:
                return (out,r,new,diag,travel,pull,flux,loss+DT*r['loss'],iteration,mismatch)
        pull,loads = target,proposed
    raise ValueError('Coupled line step did not converge')
