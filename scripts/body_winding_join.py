"""One variational cable/chassis plus an explicit articulated person and straps.

The person is not hidden in dry_mass. Straps apply reciprocal forces at their
actual 3D attachment points. This mechanical join has no electrical controller.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_winding as w,variational_environment as e
from scripts import articulated_body as b
from scripts import body_surface_contact as contact


@dataclass(frozen=True)
class Strap:
    chassis_point: tuple
    segment: int
    body_point: tuple
    rest: float
    stiffness: float
    damping: float = 0.

    def __post_init__(self):
        for p in (self.chassis_point,self.body_point):
            if not isinstance(p,tuple) or len(p)!=3 or not np.all(np.isfinite(p)):raise ValueError('Explicit finite strap attachment')
        if type(self.segment) is not int or self.segment<0:raise ValueError('Explicit segment index')
        for x in (self.rest,self.stiffness,self.damping):
            if type(x) not in (int,float) or not np.isfinite(x) or x<0:raise ValueError('Finite nonnegative strap input')


@dataclass(frozen=True)
class Model:
    mechanical: w.Model
    person: b.Model
    straps: tuple = ()
    contacts: tuple = ()

    def __post_init__(self):
        if not isinstance(self.mechanical,w.Model) or not isinstance(self.person,b.Model):raise ValueError('Explicit chassis/cable and person models')
        if self.mechanical.person_mass or self.mechanical.lower_mass:raise ValueError('Do not count the articulated person twice')
        if self.mechanical.gravity!=self.person.gravity:raise ValueError('One shared gravity field')
        if not isinstance(self.straps,tuple) or any(not isinstance(s,Strap) or s.segment>=len(self.person.segments) for s in self.straps):raise ValueError('Valid explicit strap collection')
        if not isinstance(self.contacts,tuple) or any(not isinstance(s,contact.Contact) or s.segment>=len(self.person.segments) for s in self.contacts):raise ValueError('Valid explicit contact collection')
        shapes={}
        for item in self.contacts:
            if item.segment in shapes and shapes[item.segment]!=item.radii:raise ValueError('One consistent ellipsoid per segment')
            shapes[item.segment]=item.radii

    @property
    def size(self):return self.mechanical.size+self.person.size


def validate(m,q,v):
    if np.shape(q)!=(m.size,) or np.shape(v)!=(m.size,):raise ValueError('Complete joined state')
    n=m.mechanical.size;w.validate(m.mechanical,q[:n],v[:n]);b.validate(m.person,q[n:],v[n:])


def initial(m,length=1.,stretch=1.,person_position=(0.,-.5,0.)):
    if np.shape(person_position)!=(3,) or not np.all(np.isfinite(person_position)):raise ValueError('Finite person root position')
    q,v=w.initial(m.mechanical,length=length,stretch=stretch);body=np.zeros(m.person.size);body[:3]=person_position
    return np.concatenate((q,body)),np.concatenate((v,np.zeros(m.person.size)))


def straps(m,q,v):
    n=m.mechanical.size;force=np.zeros(m.size);heat=0.;potential=0.;loads=[]
    for s in m.straps:
        a,ja=e.point(m.mechanical,q[:n],e.Point('upper',s.chassis_point));c,jc=b.point(m.person,q[n:],s.segment,s.body_point)
        delta=c-a;distance=float(np.linalg.norm(delta));extension=distance-s.rest
        if extension<=0:loads.append(0.);continue
        if distance<1e-12:raise ValueError('Unresolved strap direction')
        normal=delta/distance;relative=float(normal@(jc@v[n:]-ja@v[:n]));elastic=s.stiffness*extension;load=max(0.,elastic+s.damping*relative)
        force[:n]+=ja.T@(load*normal);force[n:]-=jc.T@(load*normal)
        heat+=(load-elastic)*relative;potential+=.5*s.stiffness*extension**2;loads.append(load)
    return force,float(heat),float(potential),tuple(loads)


def environment(m,q,v):
    n=m.mechanical.size;force,heat,u,loads=straps(m,q,v);rows=[]
    for item in m.contacts:
        row=contact.evaluate(m.person,np.asarray(q[n:]),np.asarray(v[n:]),item);force[n:]+=row['force'];heat+=row['heat'];u+=row['potential'];rows.append(row)
    return force,heat,u,loads,rows


def evaluate(m,q,v,force=None):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);validate(m,q,v);n=m.mechanical.size
    external=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    if external.shape!=(m.size,) or not np.all(np.isfinite(external)):raise ValueError('Complete finite external force')
    sf,heat,u,loads,contacts=environment(m,q,v);applied=sf+external
    cable=w.evaluate(m.mechanical,q[:n],v[:n]);person=b.evaluate(m.person,q[n:],v[n:],applied[n:])
    acc=np.concatenate((cable['acceleration']+np.linalg.solve(cable['mass'],applied[:n]),person['acceleration']))
    matrix=np.zeros((m.size,m.size));matrix[:n,:n]=cable['mass'];matrix[n:,n:]=person['mass']
    return dict(acceleration=acc,mass=matrix,energy=cable['energy']+person['energy']+u,
                heat_rate=heat+person['heat_rate'],strap_loads=loads,contacts=contacts,
                momentum=cable['momentum']+person['momentum'],angular_momentum=cable['angular_momentum']+person['angular_momentum'])


def step(m,q,v,dt,force=None):
    validate(m,q,v)
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite timestep')
    cable=m.mechanical
    if dt>.05*q[6]/cable.cells/(np.sqrt(cable.ea/cable.density)+abs(v[6])):raise ValueError('Unresolved joined cable step')
    external=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    def rhs(y):
        q=y[:m.size];v=y[m.size:2*m.size];row=evaluate(m,q,v,external)
        return np.concatenate((v,row['acceleration'],(row['heat_rate'],float(external@v))))
    y=np.concatenate((q,v,(0.,0.)));a=rhs(y);c=rhs(y+dt*a/2);d=rhs(y+dt*c/2);f=rhs(y+dt*d);end=y+dt*(a+2*c+2*d+f)/6
    validate(m,end[:m.size],end[m.size:2*m.size]);return end[:m.size],end[m.size:2*m.size],float(end[-2]),float(end[-1])
