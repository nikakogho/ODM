"""Editable point attachments and passive spring/damper force ports.

Launcher compression, ideal receiver compliance and restraint fixtures share
the same virtual-work mapping. This is not a latch/contact model.
"""
from dataclasses import dataclass
import numpy as np
from . import variational_winding as w
from scripts import variational_dissipation as dissipation,cable_bending as bending,cable_self_contact as self_contact


@dataclass(frozen=True)
class Point:
    body: str
    position: tuple = (0.,0.,0.)

    def __post_init__(self):
        if self.body not in ('upper','lower','person','hook','world'):raise ValueError('Known attachment body required')
        if not isinstance(self.position,tuple) or len(self.position)!=3 or not np.all(np.isfinite(self.position)):raise ValueError('Finite attachment coordinates required')
        if self.body=='hook' and self.position!=(0.,0.,0.):raise ValueError('Point projectile has no local offset')


def point(m,q,p):
    q=np.asarray(q)
    if p.body=='world':return np.asarray(p.position),np.zeros((3,m.size))
    if p.body=='hook':
        index=7+3*(m.cells-1);mapping=np.zeros((3,m.size));mapping[:,index:index+3]=np.eye(3)
        return q[index:index+3],mapping
    if p.body=='person':
        if not m.person_mass:raise ValueError('Person attachment requires separate person body')
        r,omega,center,velocity=w.person_kinematics(m,q);arm=r@np.asarray(p.position)
        return center+arm,velocity-w.skew(arm)@omega
    r,j=w.rotation(q[3:6]);omega=np.zeros((3,m.size));omega[:,3:6]=j;origin=np.zeros_like(omega);origin[:,:3]=np.eye(3)
    if p.body=='upper':center=q[:3];velocity=origin
    else:
        if not m.lower_mass:raise ValueError('Lower attachment requires lower body')
        r,omega,center,velocity=w.lower_kinematics(m,q,r,omega,origin)
    arm=r@np.asarray(p.position)
    return center+arm,velocity-w.skew(arm)@omega


@dataclass(frozen=True)
class Spring:
    a: Point
    b: Point
    rest: float
    stiffness: float
    damping: float = 0.
    mode: str = 'both'

    def __post_init__(self):
        if not isinstance(self.a,Point) or not isinstance(self.b,Point):raise ValueError('Explicit spring endpoints')
        if self.mode not in ('both','tension','compression'):raise ValueError('Known spring mode')
        for value in (self.rest,self.stiffness,self.damping):
            if type(value) not in (float,int) or not np.isfinite(value) or value<0:raise ValueError('Nonnegative finite spring input')

    def evaluate(self,m,q,v):
        a,ja=point(m,q,self.a);b,jb=point(m,q,self.b);delta=b-a;distance=float(np.linalg.norm(delta))
        if self.rest==0 and self.mode=='both':
            relative=(jb-ja)@v
            return -(jb-ja).T@(self.stiffness*delta+self.damping*relative),float(self.damping*(relative@relative)),float(.5*self.stiffness*(delta@delta))
        if distance<1e-12:
            if self.rest or self.damping:raise ValueError('Coincident axial spring endpoints have undefined direction')
            return np.zeros(m.size),0.,0.
        normal=delta/distance;extension=distance-self.rest;rate=float(normal@(jb-ja)@v)
        active=self.mode=='both' or (extension>0 if self.mode=='tension' else extension<0)
        if not active:return np.zeros(m.size),0.,0.
        elastic=self.stiffness*extension;load=elastic+self.damping*rate
        if self.mode=='tension':load=max(0.,load)
        if self.mode=='compression':load=min(0.,load)
        force=-(jb-ja).T@(load*normal)
        heat=(load-elastic)*rate
        return force,float(heat),float(.5*self.stiffness*extension**2)


@dataclass(frozen=True)
class Environment:
    mechanical: w.Model
    springs: tuple = ()
    dissipation: dissipation.Parameters = dissipation.Parameters(air_density=0.)
    bending: bending.Parameters = bending.Parameters()
    self_contact: self_contact.Parameters = self_contact.Parameters()

    def __post_init__(self):
        if not isinstance(self.springs,tuple) or not all(isinstance(s,Spring) for s in self.springs):raise ValueError('Explicit spring collection')
        if not isinstance(self.dissipation,dissipation.Parameters) or not isinstance(self.bending,bending.Parameters):raise ValueError('Explicit constitutive parameter types')
        if not isinstance(self.self_contact,self_contact.Parameters):raise ValueError('Explicit self-contact parameters')

    def evaluate(self,q,v):
        force=np.zeros(self.mechanical.size);heat=0.;potential=0.
        for spring in self.springs:
            f,h,u=spring.evaluate(self.mechanical,q,v);force+=f;heat+=h;potential+=u
        extra,air,strain=dissipation.evaluate(self.mechanical,q,v,self.dissipation);force+=extra;heat+=air+strain
        extra,stored=bending.evaluate(self.mechanical,q,self.bending);force+=extra;potential+=stored
        extra,stored,_=self_contact.evaluate(self.mechanical,q,self.self_contact);force+=extra;potential+=stored
        return force,heat,potential

    def __call__(self,q,v):
        force,heat,_=self.evaluate(q,v);return force,heat

    def potential(self,q):
        return sum(s.evaluate(self.mechanical,q,np.zeros(self.mechanical.size))[2] for s in self.springs)+bending.evaluate(self.mechanical,q,self.bending)[1]+self_contact.evaluate(self.mechanical,q,self.self_contact)[1]
