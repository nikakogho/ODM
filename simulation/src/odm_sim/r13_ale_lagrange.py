"""Closed two-span 1D ALE preflight with a moving guide/carrier coordinate.

q = [left material endpoint, guide position, right material endpoint,
     shared material cut, rotor angle]. Velocities are mesh-coordinate
rates, not material velocities. Consistent kinetic integrals include the
convective terms. This is not yet the 3D storage/drive runtime bridge.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from . import r13_contact_mobility as dry
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Model:
    length: float = 2.
    density: float = .2
    ea: float = 100.
    carrier_mass: float = 2.
    left_mass: float = .1
    right_mass: float = .1
    rotor_inertia: float = .01
    radius: float = .03
    mu_static: float = 0.
    mu_kinetic: float = 0.
    wrap_angle: float = math.pi
    def __post_init__(self):
        for name,value in vars(self).items(): finite(value,name,positive=name not in ('mu_static','mu_kinetic'),nonnegative=True)
        if self.mu_kinetic>self.mu_static or self.wrap_angle>=2*math.pi: raise EnergyError('invalid quasistatic wrap envelope')


@dataclass(frozen=True)
class State:
    q: tuple
    v: tuple
    time: float = 0.
    work: float = 0.
    contact_heat: float = 0.


def validate(model,state):
    if len(state.q)!=5 or len(state.v)!=5: raise EnergyError('five ALE coordinates required')
    for value in (*state.q,*state.v,state.time,state.work,state.contact_heat): finite(value,'ALE state')
    if state.time<0 or state.contact_heat<0: raise EnergyError('negative ALE clock or heat')
    if not 0<state.q[3]<model.length: raise EnergyError('finite ALE span exhausted')
    if not state.q[0]<state.q[1]<state.q[2]: raise EnergyError('1D guide ordering invalid')


def mass(model,q):
    """Exact linear-element kinetic integral; analytic in its valid branch."""
    x0,x1,x2,cut,_=q; left=cut; right=model.length-cut
    l1=(x1-x0)/left; l2=(x2-x1)/right
    basis=np.eye(5); a=basis[0]; b=basis[1]-l1*basis[3]
    c=basis[1]-l2*basis[3]; d=basis[2]
    result=model.density*left/6*(2*np.outer(a,a)+np.outer(a,b)+np.outer(b,a)+2*np.outer(b,b))
    result=result+model.density*right/6*(2*np.outer(c,c)+np.outer(c,d)+np.outer(d,c)+2*np.outer(d,d))
    return result+np.diag((model.left_mass,model.carrier_mass,model.right_mass,0.,model.rotor_inertia))


def mass_derivatives(model,q):
    # Complex-step differentiates the analytic kinetic integral without
    # subtractive cancellation. Independent real finite differences test it.
    result=np.zeros((5,5,5)); epsilon=1e-25
    for k in range(5):
        shifted=np.asarray(q,dtype=complex); shifted[k]+=1j*epsilon
        result[:,:,k]=mass(model,shifted).imag/epsilon
    return result


def potential(model,q):
    x0,x1,x2,cut,_=q; lengths=np.array((cut,model.length-cut))
    stretch=np.array((x1-x0,x2-x1))/lengths; strain=np.maximum(0.,stretch-1.)
    density=.5*model.ea*strain**2; tensions=model.ea*strain
    gradient=np.array((-tensions[0],tensions[0]-tensions[1],tensions[1],
                       density[0]-tensions[0]*stretch[0]-density[1]+tensions[1]*stretch[1],0.))
    return float(lengths@density),gradient


def friction_port(model,state):
    q=np.asarray(state.q); v=np.asarray(state.v); cut=q[3]
    l1=(q[1]-q[0])/cut; l2=(q[2]-q[1])/(model.length-cut); stretch=(l1+l2)/2
    rate1=(v[1]-v[0]-l1*v[3])/cut; rate2=(v[2]-v[1]+l2*v[3])/(model.length-cut)
    incidence=np.array((0.,0.,0.,-stretch,-model.radius))
    derivative=np.array((0.,0.,0.,-(rate1+rate2)/2,0.))
    tail=model.ea*max(0.,min(l1,l2)-1.)
    if model.mu_static and tail and model.density*(stretch*v[3])**2/stretch>.01*tail:
        raise EnergyError('outside quasistatic capstan inertia envelope')
    return incidence,derivative,tail*math.expm1(model.mu_static*model.wrap_angle),tail*math.expm1(model.mu_kinetic*model.wrap_angle)


def evaluate(model,state,force=(0.,)*5):
    validate(model,state)
    if len(force)!=5: raise EnergyError('five generalized forces required')
    for value in force: finite(value,'generalized force')
    q=np.asarray(state.q); v=np.asarray(state.v); matrix=mass(model,q); derivatives=mass_derivatives(model,q)
    stored,gradient=potential(model,q)
    m_dot=np.einsum('ijk,k->ij',derivatives,v)
    kinetic_gradient=.5*np.einsum('i,ijk,j->k',v,derivatives,v)
    acceleration=np.linalg.solve(matrix,np.asarray(force)-gradient+kinetic_gradient-m_dot@v)
    incidence,incidence_rate,static,_=friction_port(model,state)
    if static and dry.static_candidates(v,incidence[:,None],(static,)):
        inverse_port=np.linalg.solve(matrix,incidence)
        required=float((incidence@acceleration+incidence_rate@v)/(incidence@inverse_port))
        if abs(required)<=static: acceleration-=inverse_port*required
    momentum=matrix@v
    return {'acceleration':acceleration,'energy':float(.5*v@matrix@v)+stored,'mass':matrix,
            'linear_momentum':float(sum(momentum[:3])),'power':float(np.asarray(force)@v),
            'material_mass':model.density*model.length,'kinetic_gradient':kinetic_gradient,'mass_rate':m_dot,
            'energy_rate':float(v@matrix@acceleration+.5*v@m_dot@v+gradient@v)}


def contact_step(model,state,dt):
    incidence,_,static,kinetic=friction_port(model,state)
    if static==0: return state
    row=dry.advance(np.linalg.inv(mass(model,np.asarray(state.q))),state.v,np.zeros(5),incidence[:,None],(static,),(kinetic,),dt)
    return replace(state,v=tuple(map(float,row['velocity'])),contact_heat=state.contact_heat+float(row['heat'][0]))


def step(model,state,dt,force=(0.,)*5):
    finite(dt,'ALE timestep',positive=True); validate(model,state)
    wave=(model.ea/model.density)**.5
    if dt*wave>.1*min(state.q[3],model.length-state.q[3]): raise EnergyError('unresolved ALE wave timestep')
    state=contact_step(model,state,dt/2)
    y=np.array((*state.q,*state.v,state.work,state.contact_heat))
    def rhs(z,f):
        s=State(tuple(map(float,z[:5])),tuple(map(float,z[5:10])),state.time+f*dt,float(z[-2]),float(z[-1]))
        row=evaluate(model,s,force)
        return np.concatenate((s.v,row['acceleration'],(row['power'],0.)))
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    z=y+dt*(k1+2*k2+2*k3+k4)/6
    result=State(tuple(map(float,z[:5])),tuple(map(float,z[5:10])),state.time+dt,float(z[-2]),float(z[-1]))
    result=contact_step(model,result,dt/2)
    validate(model,result)
    return result
