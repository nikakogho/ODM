"""Event-bracketed RK4 for the closed Coulomb traction reference.

Static force work from numerical constraint drift and projection work have
their own ledgers; neither is renamed friction heat. This remains separate
from the supported-body/electrical runtime.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from . import r13_coulomb_traction as contact
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class State:
    mechanical: contact.sliding.chain.State
    friction_heat: float = 0.
    projection_work: float = 0.
    static_work: float = 0.
    modes: tuple | None = None
    events: tuple = ()


class Transition(Exception):
    def __init__(self,reason,indices=()): self.reason=reason; self.indices=tuple(indices)


def incidence(model,q,configuration):
    nodes=contact.sliding.chain.spatial.quadrature(configuration.order)[0]
    return np.column_stack([contact.static.incidence(model,q,u) for u in nodes]+[np.eye(len(q))[:,14]])


def select(model,state,configuration,force,known_zero=(),exclude=()):
    data=contact.system(model,state.mechanical,configuration,force(state.mechanical) if callable(force) else force)
    if known_zero:
        # A dependent contact row inherits a resolved zero velocity. This is
        # constraint algebra, not a physical low-speed sticking deadband.
        j=data['incidence']; p=data['mobility']; columns=j[:,list(known_zero)]
        remaining=p-p@columns@np.linalg.pinv(columns.T@p@columns,rcond=1e-12)@columns.T@p
        diagonal=np.diag(j.T@p@j); residual=np.diag(j.T@remaining@j); relative=j.T@data['velocity']
        known_zero=tuple(k for k in range(j.shape[1]) if k in known_zero or (abs(residual[k])<1e-10*max(1e-30,diagonal[k]) and abs(relative[k])<1e-9))
    row=contact.modes.choose(data['mobility'],data['velocity'],data['base']['acceleration'],data['incidence'],data['normal_constant'],data['normal_acceleration'],
                             data['static'],data['kinetic'],data['target'],known_zero=known_zero,exclude=exclude)
    return tuple(row['modes'])


def fixed_evaluation(model,mechanical,configuration,force,selected):
    data=contact.system(model,mechanical,configuration,force(mechanical) if callable(force) else force); base=data['base']
    row=contact.modes.fixed_mode(data['mobility'],base['acceleration'],data['incidence'],data['normal_constant'],data['normal_acceleration'],data['static'],data['kinetic'],data['target'],selected)
    if row is None: raise Transition('capacity_or_normal_limit')
    if min(p['normal_constant']+p['normal_acceleration']@row['acceleration'] for p in contact.sliding.ports(model,mechanical))<-1e-7:
        raise EnergyError('finite guide loses unilateral contact between hybrid contact points')
    relative=data['incidence'].T@data['velocity']
    zero_tolerance=64*np.finfo(float).eps*np.sum(abs(data['incidence']),axis=0)*max(float(np.max(abs(data['velocity']))),1e-30)
    resolved_relative=np.where(abs(relative)<=zero_tolerance,0.,relative)
    reversed_contacts=[k for k,mode in enumerate(selected) if mode in (-1,1) and mode*resolved_relative[k]<0]
    if reversed_contacts: raise Transition('zero_slip',reversed_contacts)
    if any(abs(relative[k])>1e-8 for k,mode in enumerate(selected) if mode==0): raise EnergyError('unresolved static velocity constraint drift')
    generalized=data['incidence']@row['forces']; reaction=-np.linalg.solve(data['gram'],data['constraint']@data['inverse']@generalized)
    constraint_power=base['constraint_power']+float((data['constraint']@data['velocity'])@reaction)
    static_work=sum(row['forces'][k]*relative[k] for k,mode in enumerate(selected) if mode==0)
    heat=-sum(row['forces'][k]*resolved_relative[k] for k,mode in enumerate(selected) if mode in (-1,1))
    return {'acceleration':row['acceleration'],'power':base['power'],'constraint_power':constraint_power,'static_power':float(static_work),'heat_power':float(heat)}


def trial(model,state,dt,configuration,force):
    s=state.mechanical; size=len(s.q); y=np.array((*s.q,*s.v,s.work,s.constraint_work,state.friction_heat,state.static_work))
    def rhs(z,f):
        mechanical=contact.sliding.chain.State(tuple(map(float,z[:size])),tuple(map(float,z[size:2*size])),s.time+f*dt,float(z[-4]),float(z[-3]))
        row=fixed_evaluation(model,mechanical,configuration,force,state.modes)
        return np.concatenate((mechanical.v,row['acceleration'],(row['power'],row['constraint_power'],row['heat_power'],row['static_power'])))
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    z=y+dt*(k1+2*k2+2*k3+k4)/6
    mechanical=contact.sliding.chain.State(tuple(map(float,z[:size])),tuple(map(float,z[size:2*size])),s.time+dt,float(z[-4]),float(z[-3]))
    fixed_evaluation(model,mechanical,configuration,force,state.modes)
    return replace(state,mechanical=mechanical,friction_heat=float(z[-2]),static_work=float(z[-1]))


def project(model,state,configuration,indices):
    if not indices: return state
    q=np.array(state.mechanical.q); v=np.array(state.mechanical.v); matrix,_=contact.sliding.chain.integrals(model,q)
    inverse=np.linalg.inv(matrix); _,constraint=contact.sliding.chain.constraint(model,q); invc=inverse@constraint.T
    mobility=inverse-invc@np.linalg.solve(constraint@invc,constraint@inverse)
    columns=incidence(model,q,configuration)[:,list(indices)]; before=.5*v@matrix@v
    v-=mobility@columns@np.linalg.lstsq(columns.T@mobility@columns,columns.T@v,rcond=1e-12)[0]
    work=float(.5*v@matrix@v-before)
    return replace(state,mechanical=replace(state.mechanical,v=tuple(map(float,v))),projection_work=state.projection_work+work)


def step(model,state,dt,configuration=contact.Contact(),force=None,event_tolerance=1e-10):
    finite(dt,'hybrid traction timestep',positive=True); finite(event_tolerance,'event tolerance',positive=True)
    contact.sliding.chain.validate(model,state.mechanical)
    for value in (state.friction_heat,state.projection_work,state.static_work): finite(value,'hybrid ledger')
    if state.friction_heat<-1e-12: raise EnergyError('negative accumulated physical friction heat')
    q=state.mechanical.q; controls=(q[12],*q[17:],q[13]); h=min(q[12]-q[15],min(b-a for a,b in zip(controls,controls[1:]))/model.arc_degree,model.cable.length-q[13])
    if dt*math.sqrt(model.cable.ea/model.cable.density)>.05*h: raise EnergyError('unresolved hybrid elastic timestep')
    if state.modes is None: state=replace(state,modes=select(model,state,configuration,force))
    else:
        if len(state.modes)!=configuration.order+1 or any(type(x) is not int or x not in (-1,0,1,2) for x in state.modes): raise EnergyError('hybrid contact-mode state mismatch')
        selected=select(model,state,configuration,force,known_zero=tuple(k for k,mode in enumerate(state.modes) if mode==0))
        if selected!=state.modes:
            event={'time':state.mechanical.time,'bracket_end':state.mechanical.time,'reason':'interval_reselection','before':state.modes,'after':selected}
            state=replace(state,modes=selected,events=(*state.events,event))
    end=state.mechanical.time+dt
    for _ in range(64):
        remaining=end-state.mechanical.time
        if remaining<=0: return state
        try:
            accepted=trial(model,state,remaining,configuration,force)
            return project(model,accepted,configuration,tuple(k for k,mode in enumerate(state.modes) if mode==0))
        except Transition as failure:
            low=0.; high=remaining; accepted=state; last_failure=failure
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5): break
                middle=(low+high)/2
                try:
                    candidate=trial(model,state,middle,configuration,force); accepted=candidate; low=middle
                except Transition as found: high=middle; last_failure=found
            old=state.modes
            zero=set(k for k,mode in enumerate(old) if mode==0)
            if last_failure.reason=='zero_slip': zero.update(last_failure.indices)
            accepted=project(model,accepted,configuration,tuple(sorted(zero)))
            selected=select(model,accepted,configuration,force,known_zero=tuple(sorted(zero)),exclude=(old,) if last_failure.reason!='zero_slip' else ())
            if selected==old and low<=event_tolerance: raise EnergyError('unresolved zero-time Coulomb transition')
            event={'time':accepted.mechanical.time,'bracket_end':state.mechanical.time+high,'reason':last_failure.reason,'before':old,'after':selected}
            state=replace(accepted,modes=selected,events=(*state.events,event))
    raise EnergyError('hybrid traction transition budget exhausted')
