"""Dynamic 1D fixed-material cable with an independently compliant termination.

Implicit midpoint resolves the coupled linear taut branch. A finite connector
mass is added to, not substituted for, the final cable half-node mass.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from .stage12a2_energy_ports import EnergyError, finite


@dataclass(frozen=True)
class Model:
    cells: int = 8
    length: float = 1.
    ea: float = 100.
    density: float = .2
    cable_viscosity: float = .01
    connector_mass: float = .05
    stiffness: float = 200.
    damping: float = .1
    anchor: float = 1.06
    retention_force: float = 100.

    def __post_init__(self):
        if type(self.cells) is not int or not 2<=self.cells<=256: raise EnergyError('invalid cells')
        for name in ('length','ea','density','connector_mass','stiffness','anchor','retention_force'):
            finite(getattr(self,name),name,positive=True)
        for name in ('cable_viscosity','damping'): finite(getattr(self,name),name,nonnegative=True)

    def operators(self, retained=True):
        n=self.cells; ds=self.length/n
        b=np.eye(n)-np.eye(n,k=-1)
        masses=np.full(n,self.density*ds); masses[-1]=self.density*ds/2+self.connector_mass
        k=b.T@b*(self.ea/ds); c=b.T@b*(self.cable_viscosity/ds)
        f=b.T@np.full(n,self.ea)
        if retained:
            k[-1,-1]+=self.stiffness; c[-1,-1]+=self.damping
            f[-1]+=self.stiffness*self.anchor
        return masses,k,c,f,b

    def equilibrium(self):
        tension=(self.anchor-self.length)/(self.length/self.ea+1/self.stiffness)
        if tension<0: raise EnergyError('equilibrium outside taut branch')
        return State(tuple(self.length*i/self.cells*(1+tension/self.ea) for i in range(1,self.cells+1)),(0.,)*self.cells)


@dataclass(frozen=True)
class State:
    positions: tuple
    velocities: tuple
    time: float = 0.
    retained: bool = True
    heat: float = 0.
    release_energy: float = 0.
    release_time: float | None = None


def inspect(model,state):
    if len(state.positions)!=model.cells or len(state.velocities)!=model.cells: raise EnergyError('state size')
    if type(state.retained) is not bool: raise EnergyError('retention flag')
    for x in state.positions+state.velocities: finite(x,'state')
    for x in (state.time,state.heat,state.release_energy): finite(x,'ledger',nonnegative=True)
    if state.release_time is not None: finite(state.release_time,'release time',nonnegative=True)
    masses,k,c,f,b=model.operators(state.retained)
    p=np.array(state.positions); v=np.array(state.velocities)
    strains=b@p-model.length/model.cells
    if min(strains)<-1e-10: raise EnergyError('slack cable requires R09 branch')
    extension=model.anchor-p[-1] if state.retained else 0.
    if extension < -1e-10: raise EnergyError('slack termination requires unilateral branch')
    cable=.5*model.ea/(model.length/model.cells)*float(strains@strains)
    termination=float(.5*model.stiffness*extension**2)
    reaction=float(model.stiffness*extension-model.damping*v[-1]) if state.retained else 0.
    if reaction < -1e-10: raise EnergyError('compressive termination outside selected branch')
    return {'energy':.5*float(masses@(v*v))+cable+termination,'cable_energy':cable,
            'termination_energy':termination,'reaction':reaction,'mass':model.density*model.length+model.connector_mass}


def _trial(model,state,dt):
    masses,k,c,f,b=model.operators(state.retained)
    p=np.array(state.positions); v=np.array(state.velocities)
    lhs=np.diag(masses)+dt*c/2+dt*dt*k/4
    vm=np.linalg.solve(lhs,masses*v+dt*(f-k@p)/2)
    next_p=p+dt*vm; next_v=2*vm-v
    return replace(state,positions=tuple(map(float,next_p)),velocities=tuple(map(float,next_v)),time=state.time+dt,
                   heat=state.heat+dt*float(vm@c@vm))


def step(model,state,dt,*,release=False):
    finite(dt,'dt',positive=True); old=inspect(model,state)
    if type(release) is not bool: raise EnergyError('release command must be boolean')
    if state.retained and (release or old['reaction']>=model.retention_force):
        broken=replace(state,retained=False,release_energy=state.release_energy+old['termination_energy'],release_time=state.time)
        return step(model,broken,dt)
    trial=_trial(model,state,dt); row=inspect(model,trial)
    if state.retained and row['reaction']>=model.retention_force:
        # Event-localized overload; midpoint trajectory is refined independently
        # by the campaign, not claimed to detect arbitrary substep force peaks.
        lo,hi=0.,dt
        for _ in range(48):
            middle=(lo+hi)/2
            if inspect(model,_trial(model,state,middle))['reaction']>=model.retention_force: hi=middle
            else: lo=middle
        event=_trial(model,state,hi); stored=inspect(model,event)['termination_energy']
        event=replace(event,retained=False,release_time=event.time,release_energy=event.release_energy+stored)
        return step(model,event,dt-hi) if dt>hi else event
    return trial
