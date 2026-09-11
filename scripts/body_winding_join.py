"""One variational cable/chassis plus an explicit articulated person and straps.

The person is not hidden in dry_mass. Straps apply reciprocal forces at their
actual 3D attachment points. This mechanical join has no electrical controller.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_winding as w,variational_environment as e
from scripts import articulated_body as b
from scripts import body_surface_contact as contact
from scripts import spherical_strap_route as routing
from scripts import body_joint_cone as joint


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
class RoutedStrap(Strap):
    wrapping_segment: int = 0
    radius: float = .2
    width: float = .05

    def __post_init__(self):
        super().__post_init__()
        if type(self.wrapping_segment) is not int or self.wrapping_segment<0:raise ValueError('Explicit routing segment')
        for value in (self.radius,self.width):
            if type(value) not in (int,float) or not np.isfinite(value) or value<=0:raise ValueError('Positive radius and strap width')


@dataclass(frozen=True)
class Model:
    mechanical: w.Model
    person: b.Model
    straps: tuple = ()
    contacts: tuple = ()
    routed_straps: tuple = ()
    cable_environment: e.Environment | None = None
    backend: str = 'reference'
    joint_cones: tuple = ()

    def __post_init__(self):
        if not isinstance(self.mechanical,w.Model) or not isinstance(self.person,b.Model):raise ValueError('Explicit chassis/cable and person models')
        if self.backend not in ('reference','compiled'):raise ValueError('Known mechanics backend')
        if not isinstance(self.joint_cones,tuple) or any(not isinstance(c,joint.Cone) or c.segment>=len(self.person.segments) for c in self.joint_cones):raise ValueError('Explicit valid joint cones')
        if self.mechanical.person_mass or self.mechanical.lower_mass:raise ValueError('Do not count the articulated person twice')
        if self.mechanical.gravity!=self.person.gravity:raise ValueError('One shared gravity field')
        if self.cable_environment is not None and (not isinstance(self.cable_environment,e.Environment) or self.cable_environment.mechanical!=self.mechanical):raise ValueError('Cable environment must own the same mechanical model')
        if not isinstance(self.straps,tuple) or any(not isinstance(s,Strap) or s.segment>=len(self.person.segments) for s in self.straps):raise ValueError('Valid explicit strap collection')
        if not isinstance(self.contacts,tuple) or any(not isinstance(s,contact.Contact) or s.segment>=len(self.person.segments) for s in self.contacts):raise ValueError('Valid explicit contact collection')
        shapes={}
        for item in self.contacts:
            if item.segment in shapes and shapes[item.segment]!=item.radii:raise ValueError('One consistent ellipsoid per segment')
            shapes[item.segment]=item.radii
        if not isinstance(self.routed_straps,tuple) or any(not isinstance(s,RoutedStrap) or max(s.segment,s.wrapping_segment)>=len(self.person.segments) for s in self.routed_straps):raise ValueError('Valid explicit routed strap collection')
        for strap in self.routed_straps:
            expected=(strap.radius,)*3
            if strap.wrapping_segment in shapes and shapes[strap.wrapping_segment]!=expected:raise ValueError('Routing sphere and contact shape disagree')
            shapes[strap.wrapping_segment]=expected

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
    n=m.mechanical.size;force,heat,u,loads=straps(m,q,v);rows=[];routes=[]
    for cone in m.joint_cones:
        extra,dissipated,stored,_=joint.evaluate(m.person,q[n:],v[n:],cone);force[n:]+=extra;heat+=dissipated;u+=stored
    if m.cable_environment is not None:
        extra,dissipated,stored=m.cable_environment.evaluate(q[:n],v[:n]);force[:n]+=extra;heat+=dissipated;u+=stored
    for item in m.contacts:
        row=contact.evaluate(m.person,np.asarray(q[n:]),np.asarray(v[n:]),item);force[n:]+=row['force'];heat+=row['heat'];u+=row['potential'];rows.append(row)
    for strap in m.routed_straps:
        a,ja=e.point(m.mechanical,q[:n],e.Point('upper',strap.chassis_point));end,jb=b.point(m.person,q[n:],strap.segment,strap.body_point)
        _,_,center,jc=b.frames(m.person,q[n:])[strap.wrapping_segment];path=routing.route(a,end,center,strap.radius)
        gradient=np.concatenate((path['gradient_a']@ja,path['gradient_b']@jb+path['gradient_center']@jc));rate=float(gradient@v);extension=max(0.,path['length']-strap.rest);elastic=strap.stiffness*extension
        tension=max(0.,elastic+strap.damping*rate) if extension>0 else 0.;force-=gradient*tension
        heat+=(tension-elastic)*rate if extension>0 else 0.;u+=.5*strap.stiffness*extension**2
        routes.append(dict(length=path['length'],load=tension,contact_angle=path['contact_angle'],pressure_pa=tension/(strap.radius*strap.width) if path['contact_angle']>0 else 0.,tangent_a=path['tangent_a'],tangent_b=path['tangent_b']))
    return force,heat,u,loads,rows,routes


def person_evaluate(m,q,v,force=None):
    if m.backend=='reference':return b.evaluate(m.person,q,v,force)
    from scripts import articulated_compiled
    return articulated_compiled.evaluate(m.person,q,v,force)


def cable_evaluate(m,q,v):
    if m.backend=='reference':return w.evaluate(m.mechanical,q,v)
    from experiments import variational_compiled as compiled
    mm=m.mechanical;acc,matrix=compiled.evaluate_raw(compiled.parameters(mm),q,v,np.zeros(mm.size));canonical=matrix@v;_,j=w.rotation(q[3:6])
    momentum=canonical[:3].copy();angular=np.cross(q[:3],canonical[:3])+np.linalg.solve(j.T,canonical[3:6])
    for i in range(mm.cells):
        k=7+3*i;momentum+=canonical[k:k+3];angular+=np.cross(q[k:k+3],canonical[k:k+3])
    return dict(acceleration=acc,mass=matrix,energy=float(.5*v@matrix@v+w.potential(mm,q)),momentum=momentum,angular_momentum=angular)


def evaluate(m,q,v,force=None):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);validate(m,q,v);n=m.mechanical.size
    external=np.zeros(m.size) if force is None else np.asarray(force,dtype=float)
    if external.shape!=(m.size,) or not np.all(np.isfinite(external)):raise ValueError('Complete finite external force')
    sf,heat,u,loads,contacts,routes=environment(m,q,v);applied=sf+external
    cable=cable_evaluate(m,q[:n],v[:n]);person=person_evaluate(m,q[n:],v[n:],applied[n:])
    acc=np.concatenate((cable['acceleration']+np.linalg.solve(cable['mass'],applied[:n]),person['acceleration']))
    matrix=np.zeros((m.size,m.size));matrix[:n,:n]=cable['mass'];matrix[n:,n:]=person['mass']
    return dict(acceleration=acc,mass=matrix,energy=cable['energy']+person['energy']+u,
                heat_rate=heat+person['heat_rate'],strap_loads=loads,contacts=contacts,routed_straps=routes,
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
