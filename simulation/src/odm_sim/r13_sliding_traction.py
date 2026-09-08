"""Pressure-dependent sliding traction in the closed storage-chain reference.

The regularized kinetic law has no static holding claim. Normal reaction
depends on the coupled acceleration, so the friction/inertia relation is
solved together rather than using an unrelated prescribed contact pressure.
"""
from dataclasses import dataclass
import math
import numpy as np
from . import r13_storage_chain as chain
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Traction:
    mu: float = .2
    velocity_scale: float = .01
    def __post_init__(self):
        finite(self.mu,'kinetic friction coefficient',nonnegative=True)
        finite(self.velocity_scale,'sliding regularization speed',positive=True)


@dataclass(frozen=True)
class State:
    mechanical: chain.State
    friction_heat: float = 0.


def ports(model,state):
    q=np.asarray(state.q); v=np.asarray(state.v); epsilon=1e-25; result=[]
    nodes,weights=chain.spatial.quadrature(model.cable.quadrature_order)
    for u,w in zip(nodes,weights):
        row,indices=chain.arc_parameters(model,q,u); stretch=row['stretch']
        _,geom,b,t,radial=chain.arc_point(model,q,u)
        udot=row['material_parameter_velocity_gradient']@v[list(indices)]
        bdot=chain.arc_point(model,q.astype(complex)+1j*epsilon*v,u+1j*epsilon*udot)[2].imag/epsilon
        normal_constant=row['tension']/model.cable.radius+model.cable.density/stretch*((bdot@v-np.asarray(model.cable.gravity))@radial)
        normal_acceleration=model.cable.density/stretch*(radial@b)
        incidence=t@(b-geom); incidence[14]-=model.cable.radius
        result.append({'incidence':incidence,'slip':float(incidence@v),'normal_constant':float(normal_constant),
                       'normal_acceleration':normal_acceleration,'length_weight':float(w*model.cable.radius*model.cable.wrap_angle)})
    return result


def evaluate(model,state,traction=Traction(),force=None):
    finite(state.friction_heat,'traction heat',nonnegative=True)
    mechanical=state.mechanical; base=chain.evaluate(model,mechanical,force,check_contact=traction.mu==0)
    if traction.mu==0: return {**base,'friction_power_loss':0.,'traction_force':np.zeros(len(mechanical.q)),'contact_condition':1.}
    q=np.asarray(mechanical.q); v=np.asarray(mechanical.v); matrix=base['mass']; _,jac=chain.constraint(model,q)
    inverse=np.linalg.inv(matrix); invj=inverse@jac.T; gram=jac@invj; mobility=inverse-invj@np.linalg.solve(gram,jac@inverse)
    contacts=ports(model,mechanical); q0=np.zeros(len(q)); qa=np.zeros_like(matrix)
    for contact in contacts:
        factor=-traction.mu*math.tanh(contact['slip']/traction.velocity_scale)*contact['length_weight']
        contact['factor']=factor
        q0+=contact['incidence']*factor*contact['normal_constant']
        qa+=factor*np.outer(contact['incidence'],contact['normal_acceleration'])
    operator=np.eye(len(q))-mobility@qa; condition=float(np.linalg.cond(operator))
    if not math.isfinite(condition) or condition>1e10: raise EnergyError('sliding contact acceleration relation ill-conditioned')
    acceleration=np.linalg.solve(operator,base['acceleration']+mobility@q0)
    friction=q0+qa@acceleration; pressure=[c['normal_constant']+c['normal_acceleration']@acceleration for c in contacts]
    if min(pressure)<-1e-7: raise EnergyError('finite guide loses unilateral contact')
    loss=-sum(c['factor']*p*c['slip'] for c,p in zip(contacts,pressure))
    if loss<-1e-12: raise EnergyError('sliding contact would create energy')
    reaction_change=-np.linalg.solve(gram,jac@inverse@friction)
    constraint_power=base['constraint_power']+float((jac@v)@reaction_change)
    return {**base,'acceleration':acceleration,'constraint_power':constraint_power,
            'energy_rate':base['energy_rate']+float(v@matrix@(acceleration-base['acceleration'])),
            'minimum_normal_per_length':float(min(pressure)),'friction_power_loss':float(max(0.,loss)),
            'traction_force':friction,'contact_condition':condition,'maximum_slip':max(abs(c['slip']) for c in contacts),
            'friction_power_identity':float(v@friction+loss)}


def step(model,state,dt,traction=Traction(),force=None):
    finite(dt,'sliding traction timestep',positive=True); chain.validate(model,state.mechanical)
    s=state.mechanical; controls=(s.q[12],*s.q[17:],s.q[13])
    h=min(s.q[12]-s.q[15],min(b-a for a,b in zip(controls,controls[1:]))/model.arc_degree,model.cable.length-s.q[13])
    if dt*math.sqrt(model.cable.ea/model.cable.density)>.05*h: raise EnergyError('unresolved sliding wave timestep')
    initial=evaluate(model,state,traction,force)
    if traction.mu:
        damping=np.zeros_like(initial['mass'])
        for contact in ports(model,s):
            normal=contact['normal_constant']+contact['normal_acceleration']@initial['acceleration']
            damping+=traction.mu*max(0.,normal)*contact['length_weight']/traction.velocity_scale*np.outer(contact['incidence'],contact['incidence'])
        values,vectors=np.linalg.eigh(initial['mass']); root_inverse=(vectors/np.sqrt(values))@vectors.T
        rate=max(0.,float(np.max(np.linalg.eigvalsh(root_inverse@damping@root_inverse))))*initial['contact_condition']
        if dt*rate>.1: raise EnergyError('unresolved sliding regularization timestep')
    size=len(s.q); y=np.array((*s.q,*s.v,s.work,s.constraint_work,state.friction_heat))
    def rhs(z,f):
        mechanical=chain.State(tuple(map(float,z[:size])),tuple(map(float,z[size:2*size])),s.time+f*dt,float(z[-3]),float(z[-2]))
        row=initial if f==0 else evaluate(model,State(mechanical,float(z[-1])),traction,force)
        return np.concatenate((mechanical.v,row['acceleration'],(row['power'],row['constraint_power'],row['friction_power_loss'])))
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    z=y+dt*(k1+2*k2+2*k3+k4)/6
    mechanical=chain.State(tuple(map(float,z[:size])),tuple(map(float,z[size:2*size])),s.time+dt,float(z[-3]),float(z[-2]))
    result=State(mechanical,float(z[-1])); evaluate(model,result,traction,force); return result
