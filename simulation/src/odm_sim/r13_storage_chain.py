"""Closed helical-storage/feed/finite-arc/active-rope inertia reference.

Seventeen coordinates retain the spatial reference layout and add stored
material length and storage-spool angle. The storage exit point is a dynamic
mesh point constrained to the actual partial-turn helix. Its material slope
matches the wound strand, avoiding a hidden velocity jump during transfer.
This remains a low-order reference, not supported-runtime enablement.
"""
from dataclasses import dataclass
import math
import numpy as np
from . import r13_spatial_ale as spatial
from . import r13_wound_geometry as winding
from .stage12a2_energy_ports import finite, EnergyError

SIZE=17


@dataclass(frozen=True)
class Model:
    cable: spatial.Model
    storage: winding.Helix
    storage_offset: tuple = (.15,-.15,0.)
    storage_core_inertia: float = .001
    def __post_init__(self):
        if self.storage.density!=self.cable.density: raise EnergyError('one material density required')
        if len(self.storage_offset)!=3: raise EnergyError('storage mount needs three coordinates')
        for x in self.storage_offset: finite(x,'storage offset')
        finite(self.storage_core_inertia,'storage core inertia',positive=True)


@dataclass(frozen=True)
class State:
    q: tuple
    v: tuple
    time: float = 0.
    work: float = 0.
    constraint_work: float = 0.


def validate(model,state):
    if len(state.q)!=SIZE or len(state.v)!=SIZE: raise EnergyError('seventeen storage-chain coordinates required')
    for x in (*state.q,*state.v,state.time,state.work,state.constraint_work): finite(x,'storage-chain state')
    if state.time<0: raise EnergyError('negative storage-chain time')
    w=state.q[15]; winding.validate_length(model.storage,w)
    if not 0<w<state.q[12]<state.q[13]<model.cable.length: raise EnergyError('finite storage-chain span exhausted')
    if np.linalg.norm(state.q[9:12])>=math.pi-.1: raise EnergyError('rotation chart requires a resolved rebase')


def storage_point(model,q,frame=None):
    r,j=spatial.rotation(q[9:12]) if frame is None else frame
    c=np.cos(q[16]); s=np.sin(q[16]); rz=np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
    p,t=winding.point(model.storage,q[15]); local=rz@p; tangent=r@rz@t
    offset=r@(np.asarray(model.storage_offset)+local); point=q[3:6]+offset
    geom=np.zeros((3,SIZE),dtype=q.dtype); geom[:,3:6]=np.eye(3); geom[:,9:12]=-spatial.skew(offset)@j
    geom[:,15]=tangent; geom[:,16]=r@np.cross((0.,0.,1.),local)
    slope=np.zeros((3,SIZE),dtype=q.dtype); slope[:,9:12]=-spatial.skew(tangent)@j
    u=q[15]/model.storage.arc_per_radian
    curvature=np.array((-model.storage.radius*np.cos(u),-model.storage.radius*np.sin(u),0.))/model.storage.arc_per_radian**2
    slope[:,15]=r@rz@curvature; slope[:,16]=r@rz@np.cross((0.,0.,1.),t)
    return point,geom,tangent,slope


def arc_point(model,q,u,frame=None):
    p,g,b,t,n=spatial.arc_point(model.cable,q[:15],u,frame)
    return p,np.pad(g,((0,0),(0,2))),np.pad(b,((0,0),(0,2))),t,n


def feed_point(model,q,u,frame=None):
    frame=spatial.rotation(q[9:12]) if frame is None else frame
    _,_,t0,d0=storage_point(model,q,frame); p1,g1,_,t1,_=arc_point(model,q,0.,frame)
    arc_h=q[13]-q[12]; stretch=model.cable.radius*model.cable.wrap_angle/arc_h
    d1=np.zeros((3,SIZE),dtype=q.dtype); d1[:,9:12]=-stretch*spatial.skew(t1)@frame[1]
    d1[:,12]=stretch/arc_h*t1; d1[:,13]=-stretch/arc_h*t1; t1=stretch*t1
    h=q[12]-q[15]; dh=np.zeros(SIZE); dh[12]=1.; dh[15]=-1.
    h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u; h01=-2*u**3+3*u*u; h11=u**3-u*u
    p0=q[:3]; g0=np.zeros((3,SIZE),dtype=q.dtype); g0[:,:3]=np.eye(3)
    point=h00*p0+h10*h*t0+h01*p1+h11*h*t1
    geom=h00*g0+h10*(h*d0+np.outer(t0,dh))+h01*g1+h11*(h*d1+np.outer(t1,dh))
    xu=(6*u*u-6*u)*p0+(3*u*u-4*u+1)*h*t0+(-6*u*u+6*u)*p1+(3*u*u-2*u)*h*t1
    material=geom.copy(); material[:,15]-=xu*(1-u)/h; material[:,12]-=xu*u/h
    return point,geom,material,xu/h


def active_point(model,q,u,frame=None):
    p,g,b,t=spatial.outer_point(model.cable,q[:15],u,'active',frame)
    return p,np.pad(g,((0,0),(0,2))),np.pad(b,((0,0),(0,2))),t


def integrals(model,q):
    """Same material partition supplies both M(q) and potential energy."""
    q=np.asarray(q,dtype=np.result_type(np.asarray(q).dtype,float)); frame=spatial.rotation(q[9:12]); r,j=frame
    matrix=np.zeros((SIZE,SIZE),dtype=q.dtype); potential=0.; g=np.asarray(model.cable.gravity)
    nodes,weights=spatial.quadrature(model.cable.quadrature_order)
    for func,h in ((feed_point,q[12]-q[15]),(active_point,model.cable.length-q[13])):
        for u,w in zip(nodes,weights):
            p,_,b,t=func(model,q,u,frame); strain=np.sqrt(t@t)-1
            matrix+=model.cable.density*h*w*b.T@b
            if np.real(strain)>0: potential+=.5*model.cable.ea*h*w*strain*strain
            potential-=model.cable.density*h*w*(g@p)
    h=q[13]-q[12]; stretch=model.cable.radius*model.cable.wrap_angle/h
    if np.real(stretch)>1: potential+=.5*model.cable.ea*h*(stretch-1)**2
    for u,w in zip(nodes,weights):
        p,_,b,_,_=arc_point(model,q,u,frame)
        matrix+=model.cable.density*h*w*b.T@b; potential-=model.cable.density*h*w*(g@p)
    matrix[3:6,3:6]+=model.cable.carrier_mass*np.eye(3)
    matrix[6:9,6:9]+=model.cable.right_mass*np.eye(3)
    matrix[9:12,9:12]+=j.T@(r@np.diag(model.cable.carrier_inertia)@r.T)@j
    potential-=model.cable.carrier_mass*(g@q[3:6])+model.cable.right_mass*(g@q[6:9])
    axis=r@np.array((0.,0.,1.))
    for index,inertia in ((14,model.cable.rotor_inertia),(16,model.storage_core_inertia)):
        spin=np.zeros(SIZE,dtype=q.dtype); spin[9:12]=axis@j; spin[index]=1.
        matrix+=inertia*np.outer(spin,spin)
    stored=winding.raw_kinetic_matrix(model.storage,q[15],q[16],model.storage_offset)
    transform=np.zeros((7,SIZE),dtype=q.dtype); transform[:3,3:6]=r.T; transform[3:6,9:12]=r.T@j; transform[6,16]=1.
    matrix+=transform.T@stored@transform
    mass,first,_=winding.raw_moments(model.storage,q[15]); c=np.cos(q[16]); s=np.sin(q[16]); rz=np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
    potential-=g@(mass*q[3:6]+r@(mass*np.asarray(model.storage_offset)+rz@first))
    return matrix,potential


def constraint(model,q):
    p,j,_,_=storage_point(model,q); jac=-j; jac[:,:3]+=np.eye(3)
    return q[:3]-p,jac


def evaluate(model,state,force=None,check_contact=True):
    validate(model,state); q=np.asarray(state.q,dtype=float); v=np.asarray(state.v,dtype=float)
    force=np.zeros(SIZE) if force is None else np.asarray(force)
    if force.shape!=(SIZE,) or not np.all(np.isfinite(force)): raise EnergyError('invalid storage-chain forces')
    matrix,potential=integrals(model,q); epsilon=1e-25; dm=np.zeros((SIZE,SIZE,SIZE)); dv=np.zeros(SIZE)
    for k in range(SIZE):
        z=q.astype(complex); z[k]+=1j*epsilon; mm,vv=integrals(model,z); dm[:,:,k]=mm.imag/epsilon; dv[k]=np.imag(vv)/epsilon
    mrate=np.einsum('ijk,k->ij',dm,v); free=np.linalg.solve(matrix,force-dv+.5*np.einsum('i,ijk,j->k',v,dm,v)-mrate@v)
    gap,jac=constraint(model,q); jacdot=constraint(model,q.astype(complex)+1j*epsilon*v)[1].imag/epsilon
    inverse_jac=np.linalg.solve(matrix,jac.T); reaction=np.linalg.solve(jac@inverse_jac,-jacdot@v-jac@free)
    acceleration=free+inverse_jac@reaction; constraint_power=float((jac@v)@reaction)
    p=matrix@v; _,j=spatial.rotation(q[9:12]); linear=p[:3]+p[3:6]+p[6:9]
    angular=np.cross(q[:3],p[:3])+np.cross(q[3:6],p[3:6])+np.cross(q[6:9],p[6:9])+np.linalg.solve(j.T,p[9:12])
    normal=[]; h=q[13]-q[12]; stretch=model.cable.radius*model.cable.wrap_angle/h; tension=model.cable.ea*max(0.,stretch-1.)
    for u in spatial.quadrature(model.cable.quadrature_order)[0]:
        _,_,b,_,radial=arc_point(model,q,u); udot=-((1-u)*v[12]+u*v[13])/h
        bdot=arc_point(model,q.astype(complex)+1j*epsilon*v,u+1j*epsilon*udot)[2].imag/epsilon
        normal.append(float(tension/model.cable.radius+model.cable.density/stretch*((b@acceleration+bdot@v-np.asarray(model.cable.gravity))@radial)))
    if check_contact and min(normal)<-1e-7: raise EnergyError('finite guide loses unilateral contact')
    return {'mass':matrix,'acceleration':acceleration,'energy':float(.5*v@matrix@v+potential),'power':float(force@v),
            'constraint_power':constraint_power,'constraint_gap':float(np.linalg.norm(gap)),
            'constraint_speed':float(np.linalg.norm(jac@v)),'constraint_acceleration':float(np.linalg.norm(jac@acceleration+jacdot@v)),
            'energy_rate':float(v@matrix@acceleration+.5*v@mrate@v+dv@v),'momenta':(linear,angular),
            'minimum_normal_per_length':min(normal),'material_mass':model.cable.density*model.cable.length}


def consistent_state(model,q,v=None):
    q=np.asarray(q,dtype=float).copy(); q[:3]=storage_point(model,q)[0]
    v=np.zeros(SIZE) if v is None else np.asarray(v,dtype=float).copy()
    v[:3]=storage_point(model,q)[1]@np.concatenate((np.zeros(3),v[3:]))
    result=State(tuple(map(float,q)),tuple(map(float,v))); validate(model,result)
    return result


def step(model,state,dt,force=None):
    finite(dt,'storage-chain timestep',positive=True); validate(model,state)
    h=min(state.q[12]-state.q[15],state.q[13]-state.q[12],model.cable.length-state.q[13])
    if dt*math.sqrt(model.cable.ea/model.cable.density)>.05*h: raise EnergyError('unresolved storage-chain wave timestep')
    y=np.array((*state.q,*state.v,state.work,state.constraint_work))
    def rhs(z,f):
        s=State(tuple(map(float,z[:SIZE])),tuple(map(float,z[SIZE:2*SIZE])),state.time+f*dt,float(z[-2]),float(z[-1]))
        row=evaluate(model,s,force)
        return np.concatenate((s.v,row['acceleration'],(row['power'],row['constraint_power'])))
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    z=y+dt*(k1+2*k2+2*k3+k4)/6
    result=State(tuple(map(float,z[:SIZE])),tuple(map(float,z[SIZE:2*SIZE])),state.time+dt,float(z[-2]),float(z[-1]))
    evaluate(model,result,force)
    return result
