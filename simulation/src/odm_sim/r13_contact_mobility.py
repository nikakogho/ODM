"""Frozen-pose articulated mobility and simultaneous dry-contact events.

This operator has no hidden fixed ground: relative rotor contact impulses
change carrier velocities through the generalized mass and joint constraint.
Full evolving-geometry composition requires its own refinement checks.
"""
from itertools import product
import math
import numpy as np
from . import stage08a_multibody_3d as body
from .stage12a2_energy_ports import finite, EnergyError


def cross_matrix(v):
    x,y,z=v
    return np.array(((0.,-z,y),(z,0.,-x),(-y,x,0.)))


def static_candidates(velocity,incidence,capacities):
    relative=incidence.T@velocity
    tolerance=32*np.finfo(float).eps*np.sum(abs(incidence),axis=0)*max(float(np.max(abs(velocity))),1e-30)
    return [j for j in range(len(capacities)) if capacities[j]>0 and abs(relative[j])<=tolerance[j]]


def static_reactions(mobility,free_acceleration,incidence,capacities,candidates):
    active=list(candidates); friction=np.zeros(len(capacities))
    while active:
        columns=incidence[:,active]
        values=np.linalg.solve(columns.T@mobility@columns,columns.T@free_acceleration)
        ratios=[abs(value)/capacities[j] for j,value in zip(active,values)]
        if max(ratios)<=1+1e-12:
            friction[active]=values; break
        active.pop(int(np.argmax(ratios)))
    return friction


def operators(model,state):
    n=len(model.rotors); size=12+n; kin=body._kinematics(model.body,state.body)
    mass=np.zeros((size,size)); constraint=np.zeros((3,size)); velocity=np.zeros(size)
    for start,suffix,m,inertia in ((0,'l',model.body.lower_mass_kg,model.body.lower_inertia_local_kg_m2),
                                   (6,'u',model.body.upper_mass_kg,model.body.upper_inertia_local_kg_m2)):
        mass[start:start+3,start:start+3]=m*np.eye(3)
        mass[start+3:start+6,start+3:start+6]=body.diagonal_world(kin['q'+suffix],inertia)
        velocity[start:start+3]=kin['v'+suffix]; velocity[start+3:start+6]=kin['w'+suffix]
        sign=1 if suffix=='l' else -1
        constraint[:,start:start+3]=sign*np.eye(3)
        constraint[:,start+3:start+6]=-sign*cross_matrix(kin['r'+suffix+'j'])
    for i,r in enumerate(model.rotors):
        suffix='l' if r.segment=='lower' else 'u'; start=3 if suffix=='l' else 9
        axis=np.asarray(body.rotate(kin['q'+suffix],r.axis)); j=r.inertia
        mass[start:start+3,12+i]=j*axis; mass[12+i,start:start+3]=j*axis; mass[12+i,12+i]=j
    velocity[12:]=state.rotor_speeds
    if np.min(np.linalg.eigvalsh(mass))<=1e-12: raise EnergyError('nonpositive generalized inertia')
    inverse=np.linalg.inv(mass); link=inverse@constraint.T
    mobility=inverse-link@np.linalg.solve(constraint@link,link.T)
    return mass,(mobility+mobility.T)/2,constraint,velocity


def choose_mode(mobility,velocity,force,incidence,static,kinetic,free_acceleration=None):
    relative=incidence.T@velocity; free=mobility@force if free_acceleration is None else np.asarray(free_acceleration); options=[]
    # Dot products after a known constraint projection need a machine-scale
    # zero test. This is not a user-adjustable physical stiction deadband.
    scale=np.sum(abs(incidence),axis=0)*max(float(np.max(abs(velocity))),1e-30)
    relative=np.where(abs(relative)<=32*np.finfo(float).eps*np.maximum(scale,1e-30),0.,relative)
    for speed,capacity in zip(relative,static):
        options.append((2,) if capacity==0 else ((0,1,-1) if speed==0 else (int(math.copysign(1.,speed)),)))
    tolerance=1e-10*max(1.,float(max(static,default=0)),float(np.max(abs(force))))
    for modes in sorted(product(*options),key=lambda x:sum(v in (-1,1) for v in x)):
        stick=[j for j,mode in enumerate(modes) if mode==0]
        friction=np.array([mode*kinetic[j] if mode in (-1,1) else 0. for j,mode in enumerate(modes)])
        if stick:
            columns=incidence[:,stick]
            friction[stick]=np.linalg.solve(columns.T@mobility@columns,columns.T@(free-mobility@incidence@friction))
        acceleration=free-mobility@incidence@friction; relative_accel=incidence.T@acceleration
        if any(abs(friction[j])>static[j]+tolerance for j in stick): continue
        if any(relative[j]==0 and mode in (-1,1) and mode*relative_accel[j]<-tolerance for j,mode in enumerate(modes)): continue
        return modes,friction,acceleration
    raise EnergyError('no admissible constrained contact mode')


def advance(mobility,velocity,force,incidence,static,kinetic,dt):
    finite(dt,'contact interval',positive=True)
    mobility=np.asarray(mobility,dtype=float); velocity=np.asarray(velocity,dtype=float).copy(); force=np.asarray(force,dtype=float)
    incidence=np.asarray(incidence,dtype=float); static=np.asarray(static,dtype=float); kinetic=np.asarray(kinetic,dtype=float)
    size=len(velocity); contacts=len(static)
    if mobility.shape!=(size,size) or force.shape!=(size,) or incidence.shape!=(size,contacts) or kinetic.shape!=static.shape:
        raise EnergyError('contact mobility dimensions')
    if any(not np.all(np.isfinite(a)) for a in (mobility,velocity,force,incidence,static,kinetic)) or np.any(kinetic<0) or np.any(kinetic>static):
        raise EnergyError('invalid contact mobility values')
    if np.max(abs(mobility-mobility.T))>1e-10 or np.min(np.linalg.eigvalsh(mobility))<-1e-10: raise EnergyError('mobility must be symmetric passive')
    if contacts and np.min(np.linalg.eigvalsh(incidence.T@mobility@incidence))<=1e-12: raise EnergyError('dependent or immobile contact rows')
    remaining=dt; heat=np.zeros(contacts); displacement=np.zeros(size); impulse=np.zeros(size); events=0
    for _ in range(64):
        if remaining<=0: break
        modes,friction,acceleration=choose_mode(mobility,velocity,force,incidence,static,kinetic)
        relative=incidence.T@velocity; relative_accel=incidence.T@acceleration
        stops=[-relative[j]/relative_accel[j] if mode in (-1,1) and relative[j]*relative_accel[j]<0 else math.inf for j,mode in enumerate(modes)]
        h=min(remaining,*stops); delta=velocity*h+.5*acceleration*h*h
        if h<=0: raise EnergyError('nonpositive contact segment')
        for j,mode in enumerate(modes):
            q=friction[j]*(incidence[:,j]@delta) if mode in (-1,1) else 0.
            if q < -1e-10: raise EnergyError('active contact work')
            heat[j]+=max(0.,q)
        impulse+=(force-incidence@friction)*h; displacement+=delta; velocity+=acceleration*h
        zero=[j for j,mode in enumerate(modes) if mode==0 or stops[j]<=h*(1+1e-13)]
        if zero:
            columns=incidence[:,zero]; velocity-=mobility@columns@np.linalg.solve(columns.T@mobility@columns,columns.T@velocity)
        remaining-=h; events+=1
    if remaining>dt*1e-12: raise EnergyError('unresolved constrained contact events')
    return {'velocity':velocity,'displacement':displacement,'heat':heat,'impulse':impulse,
            'external_work':float(force@displacement),'segments':events}
