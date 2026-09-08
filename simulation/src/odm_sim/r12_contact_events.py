"""Simultaneous three-rotor Coulomb contact modes with exact event splitting.

Static modes are preferred over spontaneous slip at zero relative speed.
Constant torques/capacities are required within an input interval.
"""
from dataclasses import replace
from itertools import product
import math
import numpy as np
from . import r06_drive as prior
from .stage12a2_energy_ports import finite, EnergyError

B=np.array(((1.,0.,0.),(-1.,1.,0.),(0.,-1.,1.)))


def mode(inertias,omega,torques,static,kinetic):
    inverse=1/np.asarray(inertias); relative=B.T@omega; options=[]
    for r,capacity in zip(relative,static):
        options.append((2,) if capacity==0 else ((0,1,-1) if r==0 else (int(math.copysign(1.,r)),)))
    for modes in sorted(product(*options),key=lambda x:sum(v in (-1,1) for v in x)):
        stick=[j for j,value in enumerate(modes) if value==0]
        friction=np.array([0. if value in (0,2) else value*kinetic[j] for j,value in enumerate(modes)])
        free=inverse*(torques-B@friction)
        if stick:
            columns=B[:,stick]
            friction[stick]=np.linalg.solve(columns.T@(inverse[:,None]*columns),columns.T@free)
        acceleration=inverse*(torques-B@friction); relative_acceleration=B.T@acceleration
        tolerance=1e-10*max(1.,max(static),float(max(abs(torques))))
        if any(abs(friction[j])>static[j]+tolerance for j in stick): continue
        if any(relative[j]==0 and value in (-1,1) and value*relative_acceleration[j]<-tolerance for j,value in enumerate(modes)): continue
        return modes,friction,acceleration
    raise EnergyError('no admissible simultaneous contact mode')


def project_known_zero(omega,inertias,contacts):
    """Roundoff-only projection at analytically located stick/stop events."""
    groups=[{0},{1},{2}]
    for edge in (0,1):
        if edge not in contacts: continue
        a=next(g for g in groups if edge in g); b=next(g for g in groups if edge+1 in g)
        if a is not b: groups.remove(a); groups.remove(b); groups.append(a|b)
    for group in groups:
        ids=sorted(group)
        common=0. if 2 in contacts and 2 in group else sum(inertias[i]*omega[i] for i in ids)/sum(inertias[i] for i in ids)
        for i in ids: omega[i]=common
    return omega


def step(drive,state,torques,dt,*,clutch=True,limiter=True,brake_fraction=0.):
    finite(dt,'dt',positive=True); finite(brake_fraction,'brake command')
    if not 0<=brake_fraction<=1 or type(clutch) is not bool or type(limiter) is not bool: raise EnergyError('invalid contact commands')
    if len(torques)!=3 or len(state.omega)!=3 or len(state.angle)!=3: raise EnergyError('three rotor states required')
    for value in (*torques,*state.omega,*state.angle,state.time,state.work,state.clutch_heat,state.limiter_heat,state.brake_heat,state.housing_impulse): finite(value,'contact state')
    if min(state.time,state.clutch_heat,state.limiter_heat,state.brake_heat)<0: raise EnergyError('negative contact ledger')
    static=np.array((drive.clutch_static if clutch else 0.,drive.limiter_static if limiter else 0.,drive.brake*brake_fraction))
    kinetic=np.array((drive.clutch_kinetic if clutch else 0.,drive.limiter_kinetic if limiter else 0.,drive.brake*brake_fraction))
    inertia=np.asarray(drive.inertias); w=np.array(state.omega,dtype=float); tau=np.array(torques,dtype=float)
    angles=np.zeros(3); heat=np.zeros(3); work=impulse=0.; remaining=dt
    for _ in range(64):
        if remaining<=0: break
        modes,friction,acceleration=mode(inertia,w,tau,static,kinetic)
        relative=B.T@w; relative_accel=B.T@acceleration
        stops=[-relative[j]/relative_accel[j] if value in (-1,1) and relative[j]*relative_accel[j]<0 else math.inf for j,value in enumerate(modes)]
        h=min(remaining,*stops)
        if h<=0: raise EnergyError('nonpositive contact event interval')
        theta=w*h+.5*acceleration*h*h; relative_angle=B.T@theta
        for j,value in enumerate(modes):
            q=friction[j]*relative_angle[j] if value in (-1,1) else 0.
            if q < -1e-10: raise EnergyError('active dry contact')
            heat[j]+=max(0.,q)
        work+=float(tau@theta); impulse-=friction[2]*h; angles+=theta; w+=acceleration*h
        zero={j for j,value in enumerate(modes) if value==0}
        zero.update(j for j,stop in enumerate(stops) if stop<=h*(1+1e-13))
        w=project_known_zero(w,inertia,zero); remaining-=h
    if remaining>1e-12*dt: raise EnergyError('too many contact events; interval unresolved')
    return replace(state,omega=tuple(map(float,w)),angle=tuple(map(float,np.asarray(state.angle)+angles)),time=state.time+dt,
                   work=state.work+work,clutch_heat=state.clutch_heat+float(heat[0]),limiter_heat=state.limiter_heat+float(heat[1]),
                   brake_heat=state.brake_heat+float(heat[2]),housing_impulse=state.housing_impulse+float(impulse))
