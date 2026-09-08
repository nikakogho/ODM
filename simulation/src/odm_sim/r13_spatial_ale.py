"""Closed spatial ALE guide/carrier inertia reference, not runtime enablement.

Two C1 Hermite variable-material spans join a finite prescribed circular arc
on a freely translating/rotating carrier. All cable mass stays in the system.
Guide contact is admissible only while its required normal force is outward.
Tangential capstan traction and wound storage are not supplied by this file.
"""
from dataclasses import dataclass
from functools import lru_cache
import math
import numpy as np
from .stage12a2_energy_ports import finite, EnergyError
from . import r13_taut_quadrature as taut

SIZE=15


def skew(v):
    x,y,z=v
    return np.array(((0.,-z,y),(z,0.,-x),(-y,x,0.)))


def rotation(vector):
    squared=vector@vector; cross=skew(vector)
    if abs(squared)<1e-10:
        sinc=1-squared/6+squared*squared/120
        cosc=.5-squared/24+squared*squared/720
        j2=1/6-squared/120+squared*squared/5040
    else:
        angle=np.sqrt(squared); sinc=np.sin(angle)/angle
        cosc=(1-np.cos(angle))/squared; j2=(1-sinc)/squared
    return np.eye(3)+sinc*cross+cosc*cross@cross,np.eye(3)+cosc*cross+j2*cross@cross


@lru_cache(maxsize=4)
def quadrature(order):
    x,w=np.polynomial.legendre.leggauss(order)
    return (x+1)/2,w/2


@dataclass(frozen=True)
class Model:
    length: float = 2.0777621944
    density: float = .2
    ea: float = 100.
    carrier_mass: float = 2.
    carrier_inertia: tuple = (2.,3.,4.)
    left_mass: float = .1
    right_mass: float = .1
    rotor_inertia: float = .01
    radius: float = .05
    wrap_angle: float = math.pi/2
    gravity: tuple = (0.,0.,0.)
    quadrature_order: int = 8
    elastic_quadrature: str = 'resolved'
    capstan_offset: tuple = (0.,0.,0.)
    def __post_init__(self):
        for name in ('length','density','ea','carrier_mass','left_mass','right_mass','rotor_inertia','radius','wrap_angle'):
            finite(getattr(self,name),name,positive=True)
        if len(self.carrier_inertia)!=3 or len(self.gravity)!=3: raise EnergyError('spatial parameter dimension')
        for value in self.carrier_inertia: finite(value,'carrier inertia',positive=True)
        for value in self.gravity: finite(value,'gravity')
        if self.wrap_angle>=2*math.pi or self.quadrature_order not in (4,8,16,32): raise EnergyError('guide geometry/quadrature domain')
        if self.elastic_quadrature not in ('fixed','resolved'): raise EnergyError('unknown elastic quadrature')
        if len(self.capstan_offset)!=3: raise EnergyError('capstan mount needs three coordinates')
        for value in self.capstan_offset: finite(value,'capstan offset')


@dataclass(frozen=True)
class State:
    q: tuple
    v: tuple
    time: float = 0.
    work: float = 0.


def validate(model,state):
    if len(state.q)!=SIZE or len(state.v)!=SIZE: raise EnergyError('fifteen spatial ALE coordinates required')
    for value in (*state.q,*state.v,state.time,state.work): finite(value,'spatial ALE state')
    if state.time<0: raise EnergyError('negative spatial ALE time')
    if not 0<state.q[12]<state.q[13]<model.length: raise EnergyError('finite material span exhausted')
    if np.linalg.norm(state.q[9:12])>=math.pi-.1: raise EnergyError('rotation chart requires a resolved rebase')


def arc_point(model,q,u,frame=None):
    r,j=rotation(q[9:12]) if frame is None else frame; angle=model.wrap_angle*u
    local=model.radius*np.array((np.cos(angle),np.sin(angle),0.))+np.asarray(model.capstan_offset)
    offset=r@local; tangent=r@np.array((-np.sin(angle),np.cos(angle),0.))
    radial=r@np.array((np.cos(angle),np.sin(angle),0.))
    point=q[3:6]+offset; geometric=np.zeros((3,SIZE),dtype=q.dtype)
    geometric[:,3:6]=np.eye(3); geometric[:,9:12]=-skew(offset)@j
    material=geometric.copy(); stretch=model.radius*model.wrap_angle/(q[13]-q[12])
    material[:,12]=-(1-u)*stretch*tangent; material[:,13]=-u*stretch*tangent
    return point,geometric,material,tangent,radial


def outer_point(model,q,u,side,frame=None):
    """C1 material interpolation: no velocity jump at a moving arc boundary.

    The outer end slope equals the chord; the inner slope equals the arc's
    material derivative. This is a low-order reference, not a resolved cable.
    """
    h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u
    h01=-2*u**3+3*u*u; h11=u**3-u*u
    d00=6*u*u-6*u; d10=3*u*u-4*u+1
    d01=-6*u*u+6*u; d11=3*u*u-2*u
    arc_length=q[13]-q[12]; stretch=model.radius*model.wrap_angle/arc_length
    frame=rotation(q[9:12]) if frame is None else frame
    _,j=frame; dtype=q.dtype
    if side=='feed':
        p,g,_,t,_=arc_point(model,q,0.,frame); h=q[12]
        end=np.zeros((3,SIZE),dtype=dtype); end[:,:3]=np.eye(3)
        coefficient=h11*h*stretch
        point=(h00-h10)*q[:3]+(h01+h10)*p+coefficient*t
        xu=(d00-d10)*q[:3]+(d01+d10)*p+d11*h*stretch*t
        geometric=(h00-h10)*end+(h01+h10)*g
        geometric[:,9:12]-=coefficient*skew(t)@j
        geometric[:,12]+=h11*(stretch+h*stretch/arc_length)*t
        geometric[:,13]-=h11*h*stretch/arc_length*t
        material=geometric.copy(); material[:,12]-=xu*u/h
    elif side=='active':
        p,g,_,t,_=arc_point(model,q,1.,frame); h=model.length-q[13]
        end=np.zeros((3,SIZE),dtype=dtype); end[:,6:9]=np.eye(3)
        coefficient=h10*h*stretch
        point=(h00-h11)*p+(h01+h11)*q[6:9]+coefficient*t
        xu=(d00-d11)*p+(d01+d11)*q[6:9]+d10*h*stretch*t
        geometric=(h00-h11)*g+(h01+h11)*end
        geometric[:,9:12]-=coefficient*skew(t)@j
        geometric[:,12]+=h10*h*stretch/arc_length*t
        geometric[:,13]-=h10*(stretch+h*stretch/arc_length)*t
        material=geometric.copy(); material[:,13]-=xu*(1-u)/h
    else: raise EnergyError('unknown spatial span')
    return point,geometric,material,xu/h


def mass(model,q):
    q=np.asarray(q,dtype=np.result_type(np.asarray(q).dtype,float)); dtype=q.dtype; result=np.zeros((SIZE,SIZE),dtype=dtype)
    frame=rotation(q[9:12])
    nodes,weights=quadrature(model.quadrature_order)
    for side,h in (('feed',q[12]),('active',model.length-q[13])):
        for u,w in zip(nodes,weights):
            material=outer_point(model,q,u,side,frame)[2]
            result+=model.density*h*w*material.T@material
    for u,w in zip(nodes,weights):
        material=arc_point(model,q,u,frame)[2]
        result+=model.density*(q[13]-q[12])*w*material.T@material
    result[:3,:3]+=model.left_mass*np.eye(3); result[3:6,3:6]+=model.carrier_mass*np.eye(3); result[6:9,6:9]+=model.right_mass*np.eye(3)
    r,j=frame; result[9:12,9:12]+=j.T@(r@np.diag(model.carrier_inertia)@r.T)@j
    spin=np.zeros(SIZE,dtype=dtype); spin[9:12]=(r@np.array((0.,0.,1.)))@j; spin[14]=1.
    return result+model.rotor_inertia*np.outer(spin,spin)


def potential(model,q):
    total=0.; nodes,weights=quadrature(model.quadrature_order); g=np.asarray(model.gravity)
    frame=rotation(q[9:12])
    for side,h in (('feed',q[12]),('active',model.length-q[13])):
        for u,w in zip(nodes,weights):
            point,_,_,derivative=outer_point(model,q,u,side,frame)
            strain=np.sqrt(derivative@derivative)-1
            if model.elastic_quadrature=='fixed' and np.real(strain)>0: total+=.5*model.ea*h*w*strain*strain
            total-=model.density*h*w*(g@point)
        if model.elastic_quadrature=='resolved':
            total+=taut.elastic_integral(lambda u: outer_point(model,q,u,side,frame)[3],model.ea,h,nodes,weights)
    h=q[13]-q[12]; strain=model.radius*model.wrap_angle/h-1
    if np.real(strain)>0: total+=.5*model.ea*h*strain*strain
    total-=model.left_mass*(g@q[:3])+model.carrier_mass*(g@q[3:6])+model.right_mass*(g@q[6:9])
    for u,w in zip(nodes,weights): total-=model.density*h*w*(g@arc_point(model,q,u,frame)[0])
    return total


def derivatives(model,q):
    epsilon=1e-25; dm=np.zeros((SIZE,SIZE,SIZE)); dv=np.zeros(SIZE)
    for k in range(SIZE):
        z=np.asarray(q,dtype=complex); z[k]+=1j*epsilon
        dm[:,:,k]=mass(model,z).imag/epsilon; dv[k]=np.imag(potential(model,z))/epsilon
    return dm,dv


def momenta(model,q,v):
    p=mass(model,q)@v; _,j=rotation(q[9:12])
    linear=p[:3]+p[3:6]+p[6:9]
    angular=np.cross(q[:3],p[:3])+np.cross(q[3:6],p[3:6])+np.cross(q[6:9],p[6:9])+np.linalg.solve(j.T,p[9:12])
    return linear,angular


def evaluate(model,state,force=None,check_contact=True):
    validate(model,state); q=np.asarray(state.q,dtype=float); v=np.asarray(state.v,dtype=float)
    if force is None: force=np.zeros(SIZE)
    force=np.asarray(force)
    if force.shape!=(SIZE,) or not np.all(np.isfinite(force)): raise EnergyError('invalid spatial generalized forces')
    matrix=mass(model,q); dm,dv=derivatives(model,q); mrate=np.einsum('ijk,k->ij',dm,v)
    acceleration=np.linalg.solve(matrix,force-dv+.5*np.einsum('i,ijk,j->k',v,dm,v)-mrate@v)
    normal=[]; stretch=model.radius*model.wrap_angle/(q[13]-q[12]); tension=model.ea*max(0.,stretch-1.)
    for u in quadrature(model.quadrature_order)[0]:
        _,_,b,_,radial=arc_point(model,q,u); udot=-((1-u)*v[12]+u*v[13])/(q[13]-q[12])
        epsilon=1e-25; z=q.astype(complex)+1j*epsilon*v
        bdot=arc_point(model,z,u+1j*epsilon*udot)[2].imag/epsilon
        material_acceleration=b@acceleration+bdot@v
        normal.append(float(tension/model.radius+model.density/stretch*((material_acceleration-np.asarray(model.gravity))@radial)))
    if check_contact and min(normal)<-1e-7: raise EnergyError('finite guide loses unilateral contact')
    return {'mass':matrix,'acceleration':acceleration,'energy':float(.5*v@matrix@v+potential(model,q)),
            'power':float(force@v),'energy_rate':float(v@matrix@acceleration+.5*v@mrate@v+dv@v),
            'momenta':momenta(model,q,v),'minimum_normal_per_length':min(normal),
            'material_mass':model.density*model.length}


def step(model,state,dt,force=None):
    finite(dt,'spatial ALE timestep',positive=True); validate(model,state)
    h=min(state.q[12],state.q[13]-state.q[12],model.length-state.q[13])
    if dt*(model.ea/model.density)**.5>.05*h: raise EnergyError('unresolved spatial ALE wave timestep')
    y=np.array((*state.q,*state.v,state.work))
    def rhs(z,f):
        s=State(tuple(map(float,z[:SIZE])),tuple(map(float,z[SIZE:2*SIZE])),state.time+f*dt,float(z[-1]))
        row=evaluate(model,s,force)
        return np.concatenate((s.v,row['acceleration'],(row['power'],)))
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    z=y+dt*(k1+2*k2+2*k3+k4)/6
    result=State(tuple(map(float,z[:SIZE])),tuple(map(float,z[SIZE:2*SIZE])),state.time+dt,float(z[-1]))
    evaluate(model,result,force)
    return result
