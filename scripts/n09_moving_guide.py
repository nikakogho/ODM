"""Body-owned spherical fairlead contact port, not a qualified cable route.

This is a finite sliding obstacle attached to an existing rigid body, NOT a
rolling pulley. Its mass/inertia must be included in that body's inventory.
Rigid surface velocity is evaluated at the penalty contact location so equal
and opposite friction has an exactly matching moment arm. Contact resolution,
real shape, bending and route feasibility are separate requirements.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_environment as e,variational_winding as w
from scripts.n09_guide_contact import Sphere
from scripts.variational_dissipation import quadrature_rule


@dataclass(frozen=True)
class Guide:
    body: str
    center: tuple
    radius: float
    stiffness: float = 100000.
    friction: float = 0.
    speed_regularization: float = .001

    def __post_init__(self):
        if self.body not in ('world','upper','person'):raise ValueError('Explicit rigid guide owner required')
        Sphere(self.center,self.radius,self.stiffness,self.friction,self.speed_regularization)


def owner(m,q,g):
    center,J=e.point(m,q,e.Point(g.body,g.center));omega=np.zeros((3,m.size))
    if g.body=='upper':omega[:,3:6]=w.rotation(q[3:6])[1]
    elif g.body=='person':omega=w.person_kinematics(m,q)[1]
    return center,J,omega


def evaluate(m,q,v,guides,order=8):
    if not isinstance(guides,tuple) or not all(isinstance(g,Guide) for g in guides):raise ValueError('Explicit moving-guide collection')
    if order not in (4,8,16,32):raise ValueError('Declared guide quadrature')
    w.validate(m,q,v);q=np.asarray(q);v=np.asarray(v)
    force=np.zeros(m.size);heat=0.;energy=0.;reaction=np.zeros((len(guides),3));moment=np.zeros_like(reaction);maxdepth=0.
    points,maps=w.kinematics(m,q)[3:];nodes,weights=quadrature_rule(order)
    owners=[owner(m,q,g) for g in guides]
    for i in range(m.cells):
        h,hp,b=w.reference_element(m,q[6],i)
        gradient=(points[i+1]-points[i])/h
        for node,weight in zip(nodes,weights):
            z=(node+1)/2;measure=weight*h/2;p=(1-z)*points[i]+z*points[i+1]
            spatial=(1-z)*maps[i]+z*maps[i+1]
            material=spatial.copy();material[:,6]+=(1-b-z*hp)*gradient
            for k,(g,(center,J,omega)) in enumerate(zip(guides,owners)):
                delta=p-center;distance=np.linalg.norm(delta);depth=g.radius+m.diameter/2-distance
                if depth<=0:continue
                if distance<1e-10:raise ValueError('Guide center intersection has undefined normal')
                normal=delta/distance;load=g.stiffness*depth*measure;elastic=load*normal
                value=.5*g.stiffness*depth**2*measure;energy+=value
                force+=(spatial-J).T@elastic;force[6]-=value*hp/h
                surface=J-w.skew(delta)@omega;relative_map=material-surface
                velocity=relative_map@v;tangent=velocity-normal*(normal@velocity)
                sliding=-g.friction*load*tangent/np.sqrt(tangent@tangent+g.speed_regularization**2)
                force+=relative_map.T@sliding;heat-=float(sliding@velocity)
                reaction[k]-=elastic+sliding;moment[k]-=np.cross(delta,sliding)
                maxdepth=max(maxdepth,float(depth))
    return force,float(heat),float(energy),dict(owner_reaction_N=reaction,owner_moment_Nm=moment,penetration_m=maxdepth)


@dataclass(frozen=True)
class Environment:
    base: object
    guides: tuple = ()
    order: int = 8

    def __post_init__(self):
        if not isinstance(self.guides,tuple) or not all(isinstance(g,Guide) for g in self.guides) or self.order not in (4,8,16,32):raise ValueError('Explicit moving-guide configuration')

    @property
    def mechanical(self):return self.base.mechanical

    def evaluate(self,q,v):
        f,h,u=self.base.evaluate(q,v);extra,heat,value,_=evaluate(self.mechanical,q,v,self.guides,self.order)
        return f+extra,h+heat,u+value

    def __call__(self,q,v):
        f,h,_=self.evaluate(q,v);return f,h

    def potential(self,q):
        return self.base.potential(q)+evaluate(self.mechanical,q,np.zeros(self.mechanical.size),self.guides,self.order)[2]
