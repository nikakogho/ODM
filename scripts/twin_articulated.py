"""Two cable/chassis systems joined to one parameterized articulated person.

Mechanical/force assembly only; the actual-current join is a separate gate.
"""
from dataclasses import dataclass
import numpy as np
from scripts import twin_winding as twin,articulated_body as body,body_winding_join as harness,twin_environment as environment


@dataclass(frozen=True)
class Model:
    cable: twin.Model
    person: body.Model
    straps: tuple = ()
    contacts: tuple = ()
    routed_straps: tuple = ()
    joint_cones: tuple = ()
    cable_environment: environment.Environment | None = None
    backend: str = 'reference'

    def __post_init__(self):
        if not isinstance(self.cable,twin.Model) or self.cable.mechanical.person_mass:raise ValueError('Twin chassis must not duplicate the articulated person')
        if self.cable_environment is not None and (not isinstance(self.cable_environment,environment.Environment) or self.cable_environment.mechanical!=self.cable):raise ValueError('Matching twin cable environment')
        self.harness_model()

    @property
    def size(self):return self.cable.size+self.person.size

    def harness_model(self):return harness.Model(self.cable.component(0),self.person,self.straps,self.contacts,self.routed_straps,None,self.backend,self.joint_cones)

    def harness_indices(self):return np.concatenate((self.cable.indices(0),np.arange(self.cable.size,self.size)))


def initial(m,length=1.,stretch=1.,person_position=(0.,-.5,0.)):
    q,v=twin.initial(m.cable,length,stretch);p=np.zeros(m.person.size);p[:3]=person_position
    return np.concatenate((q,p)),np.concatenate((v,np.zeros(m.person.size)))


def validate(m,q,v):
    if np.shape(q)!=(m.size,) or np.shape(v)!=(m.size,):raise ValueError('Complete articulated twin state')
    for i in (0,1):
        index=m.cable.indices(i);twin.w.validate(m.cable.component(i),np.asarray(q)[index],np.asarray(v)[index])
    body.validate(m.person,np.asarray(q)[m.cable.size:],np.asarray(v)[m.cable.size:])


def harness_loads(m,q,v):
    index=m.harness_indices();force=np.zeros(m.size);local,heat,potential,straps,contacts,routes=harness.environment(m.harness_model(),q[index],v[index]);force[index]+=local
    return force,heat,potential


def loads(m,q,v):
    force,heat,potential=harness_loads(m,q,v)
    if m.cable_environment is not None:
        extra,h,u=m.cable_environment.evaluate(q[:m.cable.size],v[:m.cable.size]);force[:m.cable.size]+=extra;heat+=h;potential+=u
    return force,heat,potential


def mass(m,q):
    n=m.cable.size;matrix=np.zeros((m.size,m.size),dtype=np.asarray(q).dtype);matrix[:n,:n]=twin.mass(m.cable,np.asarray(q)[:n]);matrix[n:,n:]=body.mass(m.person,np.asarray(q)[n:]);return matrix


def evaluate(m,q,v,force=None):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);validate(m,q,v);n=m.cable.size;external=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    if external.shape!=(m.size,) or not np.all(np.isfinite(external)):raise ValueError('Complete finite external force')
    applied,heat,potential=loads(m,q,v);applied+=external;cable=twin.evaluate(m.cable,q[:n],v[:n],applied[:n]);person=harness.person_evaluate(m.harness_model(),q[n:],v[n:],applied[n:]);matrix=np.zeros((m.size,m.size));matrix[:n,:n]=cable['mass'];matrix[n:,n:]=person['mass']
    return dict(acceleration=np.concatenate((cable['acceleration'],person['acceleration'])),mass=matrix,energy=cable['energy']+person['energy']+potential,heat_rate=heat+person['heat_rate'],momentum=cable['momentum']+person['momentum'],angular_momentum=cable['angular_momentum']+person['angular_momentum'])


def step(m,q,v,dt):
    validate(m,q,v)
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite step')
    for i in (0,1):
        index=m.cable.indices(i);mm=m.cable.component(i)
        if dt>.05*q[index[6]]/mm.cells/(np.sqrt(mm.ea/mm.density)+abs(v[index[6]])):raise ValueError('Unresolved articulated twin cable step')
    def rhs(y):
        row=evaluate(m,y[:m.size],y[m.size:2*m.size]);return np.concatenate((y[m.size:2*m.size],row['acceleration'],(row['heat_rate'],)))
    y=np.concatenate((q,v,(0.,)));a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c);end=y+dt*(a+2*b+2*c+d)/6;return end[:m.size],end[m.size:2*m.size],float(end[-1])
