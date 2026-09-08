"""Spatial cable, bending and stationary finite-radius guide contact.

Guide lateral surfaces use a soft penalty; axial end/rim contact is outside
this component's domain. Self-contact is detected and rejected, not simulated
as transparent crossings. Torsion has a separate verified port model.
"""
from dataclasses import dataclass
from functools import lru_cache
import math
import numpy as np
from . import r10_planar_cable as base
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Guide:
    center: tuple = (0.,0.,0.)
    axis: tuple = (0.,0.,1.)
    velocity: tuple = (0.,0.,0.)
    angular_velocity: tuple = (0.,0.,0.)
    radius: float = .05
    half_length: float = .1
    stiffness: float = 1000.
    damping: float = 2.
    friction: float = .1
    slip_regularization: float = .01
    quadrature_order: int = 0

    def __post_init__(self):
        if type(self.quadrature_order) is not int or self.quadrature_order not in (0,2,4,8,16):
            raise EnergyError('guide quadrature order must be 0, 2, 4, 8 or 16')
        for vec in (self.center,self.axis,self.velocity,self.angular_velocity):
            if len(vec)!=3: raise EnergyError('guide requires spatial vectors')
            for x in vec: finite(x,'guide vector')
        if abs(np.linalg.norm(self.axis)-1)>1e-10: raise EnergyError('unit guide axis required')
        for name in ('radius','half_length','stiffness','slip_regularization'): finite(getattr(self,name),name,positive=True)
        for name in ('damping','friction'): finite(getattr(self,name),name,nonnegative=True)

    def pose(self,time):
        center=np.asarray(self.center)+time*np.asarray(self.velocity)
        axis=np.asarray(self.axis); omega=np.asarray(self.angular_velocity); speed=float(np.linalg.norm(omega))
        if speed:
            u=omega/speed; angle=speed*time
            axis=axis*math.cos(angle)+np.cross(u,axis)*math.sin(angle)+u*(u@axis)*(1-math.cos(angle))
        return center,axis


@lru_cache(maxsize=4)
def gauss(order):
    return np.polynomial.legendre.leggauss(order)


def contact_samples(guide,radial_start,radial_edge,effective_radius):
    """Reference-length quadrature on the actual penetrating segment interval.

    Order zero preserves the historical closest-point lumped approximation.
    """
    a=float(radial_edge@radial_edge); b=2*float(radial_start@radial_edge)
    if guide.quadrature_order==0:
        return ((max(0.,min(1.,-b/(2*a))) if a>1e-24 else .5,1.),)
    c=float(radial_start@radial_start)-effective_radius**2
    if a<=1e-24:
        if c>=0: return ()
        lo,hi=0.,1.
    else:
        discriminant=b*b-4*a*c
        if discriminant<=0: return ()
        root=math.sqrt(discriminant)
        lo=max(0.,(-b-root)/(2*a)); hi=min(1.,(-b+root)/(2*a))
        if hi<=lo: return ()
    nodes,weights=gauss(guide.quadrature_order)
    return tuple((float((lo+hi)/2+x*(hi-lo)/2),float(w*(hi-lo)/2)) for x,w in zip(nodes,weights))


def segment_distance(a,b,c,d):
    """Closest distance between closed segments; endpoints and interior tested."""
    a,b,c,d=map(np.asarray,(a,b,c,d)); u=b-a; v=d-c; w=a-c
    aa=float(u@u); bb=float(u@v); cc=float(v@v); dd=float(u@w); ee=float(v@w)
    if min(aa,cc)<=1e-24: raise EnergyError('collapsed segment')
    candidates=[]
    det=aa*cc-bb*bb
    if det>1e-14*aa*cc:
        s=(bb*ee-cc*dd)/det; t=(aa*ee-bb*dd)/det
        if 0<=s<=1 and 0<=t<=1: candidates.append(np.linalg.norm(w+s*u-t*v))
    for s in (0.,1.):
        t=max(0.,min(1.,(ee+s*bb)/cc)); candidates.append(np.linalg.norm(w+s*u-t*v))
    for t in (0.,1.):
        s=max(0.,min(1.,(t*bb-dd)/aa)); candidates.append(np.linalg.norm(w+s*u-t*v))
    return float(min(candidates))


def self_contact_guard(p,diameter,h):
    lower=np.minimum(p[:-1],p[1:]); upper=np.maximum(p[:-1],p[1:]); n=len(lower)
    possible=np.all(lower[:,None,:]<=upper[None,:,:]+diameter,axis=2)&np.all(lower[None,:,:]<=upper[:,None,:]+diameter,axis=2)
    for i,j in zip(*np.where(np.triu(possible,2))):
        if (j-i-1)*h<diameter: continue
        if segment_distance(p[i],p[i+1],p[j],p[j+1])<diameter:
            raise EnergyError('self-contact requires a resolved nonpenetrating contact model')


@dataclass(frozen=True)
class Model(base.Model):
    dimension: int = 3
    gravity: tuple = (0.,0.,-9.80665)
    floor_axis: int = 2
    bending_stiffness: float = .00001
    diameter: float = .005
    guides: tuple = ()

    def __post_init__(self):
        super().__post_init__()
        if self.dimension!=3: raise EnergyError('spatial model requires three coordinates')
        finite(self.bending_stiffness,'EI',nonnegative=True); finite(self.diameter,'cable diameter',positive=True)
        if any(not isinstance(g,Guide) for g in self.guides): raise EnergyError('invalid guide network')

    def additional_terms(self,state):
        p=np.asarray(state.positions); v=np.asarray(state.velocities); n=self.cells; h=(state.b-state.a)/n
        self_contact_guard(p,self.diameter,h)
        force=np.zeros_like(p); external=np.zeros_like(p); nodal_energy=np.zeros(n+1); loss=work=0.; limit=math.inf; wrenches=[]
        edges=np.diff(p,axis=0); lengths=np.linalg.norm(edges,axis=1); tangent=edges/lengths[:,None]
        if self.bending_stiffness:
            delta=np.diff(tangent,axis=0); factor=self.bending_stiffness/h
            left=-factor*(delta-tangent[:-1]*np.sum(tangent[:-1]*delta,axis=1)[:,None])/lengths[:-1,None]
            right=factor*(delta-tangent[1:]*np.sum(tangent[1:]*delta,axis=1)[:,None])/lengths[1:,None]
            force[:-2]+=left; force[1:-1]+=-left+right; force[2:]-=right
            nodal_energy[1:-1]+=.5*factor*np.sum(delta*delta,axis=1)
            limit=min(limit,.1*math.sqrt(self.rho*h**4/self.bending_stiffness))
        for guide in self.guides:
            center,axis=guide.pose(state.time); resultant=np.zeros(3); moment=np.zeros(3)
            for j in range(n):
                edge=edges[j]; start=p[j]-center
                radial_start=start-axis*(start@axis); radial_edge=edge-axis*(edge@axis)
                for t,weight in contact_samples(guide,radial_start,radial_edge,guide.radius+self.diameter/2):
                    point=p[j]+t*edge; radial=point-center-axis*((point-center)@axis); radius=float(np.linalg.norm(radial))
                    penetration=guide.radius+self.diameter/2-radius
                    if penetration<=0: continue
                    if abs(float((point-center)@axis))>=guide.half_length: raise EnergyError('guide rim/end contact outside lateral-surface model')
                    if radius<1e-12: raise EnergyError('undefined guide-axis contact normal')
                    surface=np.asarray(guide.velocity)+np.cross(np.asarray(guide.angular_velocity),point-center)
                    normal=radial/radius; speed=(1-t)*v[j]+t*v[j+1]-surface; vn=float(speed@normal)
                    spring=guide.stiffness*penetration; load=max(0.,spring-guide.damping*vn)
                    tangent_speed=speed-vn*normal
                    friction=-guide.friction*load*tangent_speed/math.sqrt(float(tangent_speed@tangent_speed)+guide.slip_regularization**2)
                    measure=h*weight; contact=measure*(load*normal+friction)
                    external[j]+=(1-t)*contact; external[j+1]+=t*contact
                    resultant-=contact; moment-=np.cross(point-center,contact); work+=float(contact@surface)
                    stored=.5*measure*guide.stiffness*penetration**2
                    nodal_energy[j]+=(1-t)*stored; nodal_energy[j+1]+=t*stored
                    loss+=measure*((load-spring)*(-vn)-float(friction@tangent_speed))
                    limit=min(limit,.1*math.sqrt(self.rho/guide.stiffness),.1*self.rho/(guide.damping+guide.friction*load/guide.slip_regularization+1e-30))
            wrenches.append({'force_on_guide':tuple(map(float,resultant)),'moment_on_guide':tuple(map(float,moment))})
        force+=external
        measure=np.full(n+1,h); measure[[0,-1]]/=2
        return {'force':force,'external_force':external,'energy':float(np.sum(nodal_energy)),
                'reference_energy':nodal_energy/measure,'loss':loss,'dt_limit':limit,'work':work,'guide_wrenches':wrenches}


State=base.State


def evaluate(model,state): return base.evaluate(model,state,end_forces=((0.,0.,0.),(0.,0.,0.)))


def step(model,state,dt,*,wa=0.,wb=0.,end_forces=((0.,0.,0.),(0.,0.,0.))):
    return base.step(model,state,dt,wa=wa,wb=wb,end_forces=end_forces)
