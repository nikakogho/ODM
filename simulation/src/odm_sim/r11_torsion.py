"""Isotropic thin-rope material twist port in a parallel-transported frame.

This scalar port does not assert a measured GJ or solve cross-section contact.
"""
from dataclasses import dataclass
import numpy as np
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Model:
    cells: int = 8
    length: float = 1.
    rigidity: float = .0001
    density: float = .2
    radius: float = .0025
    rotary_inertia_per_length: float | None = None
    viscosity: float = .000001

    def __post_init__(self):
        if type(self.cells) is not int or not 2<=self.cells<=256: raise EnergyError('invalid torsion cells')
        for name in ('length','rigidity','density','radius'): finite(getattr(self,name),name,positive=True)
        if self.rotary_inertia_per_length is not None:
            finite(self.rotary_inertia_per_length,'rotary inertia',positive=True)
            if self.rotary_inertia_per_length>self.density*self.radius**2: raise EnergyError('rotary inertia exceeds stated material radius bound')
        finite(self.viscosity,'torsional viscosity',nonnegative=True)

    def operators(self):
        h=self.length/self.cells; b=np.diff(np.eye(self.cells+1),axis=0)
        inertia=self.rotary_inertia_per_length if self.rotary_inertia_per_length is not None else self.density*self.radius**2/2
        mass=np.full(self.cells+1,inertia*h); mass[[0,-1]]/=2
        return mass,self.rigidity/h*(b.T@b),self.viscosity/h*(b.T@b)


@dataclass(frozen=True)
class State:
    angles: tuple
    speeds: tuple
    time: float = 0.
    heat: float = 0.
    work: float = 0.


def inventory(model,state):
    if len(state.angles)!=model.cells+1 or len(state.speeds)!=model.cells+1: raise EnergyError('torsional state dimensions')
    for x in (*state.angles,*state.speeds,state.time,state.heat,state.work): finite(x,'torsional state')
    mass,k,_=model.operators(); q=np.array(state.angles); v=np.array(state.speeds)
    return {'energy':float(.5*(mass@(v*v)+q@k@q)),'angular_momentum':float(mass@v)}


def step(model,state,dt,torques):
    finite(dt,'dt',positive=True); inventory(model,state)
    if len(torques)!=model.cells+1: raise EnergyError('torsion load dimensions')
    for t in torques: finite(t,'torsion load')
    mass,k,c=model.operators(); q=np.array(state.angles); v=np.array(state.speeds); tau=np.array(torques)
    vm=np.linalg.solve(np.diag(mass)+dt*c/2+dt*dt*k/4,mass*v+dt*(tau-k@q)/2)
    return State(tuple(map(float,q+dt*vm)),tuple(map(float,2*vm-v)),state.time+dt,
                 state.heat+dt*float(vm@c@vm),state.work+dt*float(tau@vm))
