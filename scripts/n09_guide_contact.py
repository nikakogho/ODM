"""Finite-radius stationary guide port; no zero-radius capstan or no-slip claim.

Penalty potential is integrated per deployed reference length. Sliding friction
uses material velocity, not mesh velocity. Guide reactions belong to the fixed
world support. Moving/rotating guide ownership is deliberately not supported.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_winding as w
from scripts.variational_dissipation import quadrature_rule


@dataclass(frozen=True)
class Sphere:
    center: tuple
    radius: float
    stiffness: float = 100000.
    friction: float = 0.
    speed_regularization: float = .001

    def __post_init__(self):
        if not isinstance(self.center,tuple) or len(self.center)!=3 or not np.all(np.isfinite(self.center)):raise ValueError('Finite fixed-world guide center')
        for key in ('radius','stiffness','speed_regularization'):
            value=getattr(self,key)
            if type(value) not in (int,float) or not np.isfinite(value) or value<=0:raise ValueError('Positive finite guide inputs')
        if type(self.friction) not in (int,float) or not np.isfinite(self.friction) or not 0<=self.friction<=2:raise ValueError('Explicit bounded friction coefficient')


def evaluate(m,q,v,guides,order=8):
    if not isinstance(guides,tuple) or not all(isinstance(g,Sphere) for g in guides):raise ValueError('Explicit fixed guide collection')
    if order not in (4,8,16,32):raise ValueError('Declared guide quadrature')
    w.validate(m,q,v);q=np.asarray(q);v=np.asarray(v);force=np.zeros(m.size);heat=0.;energy=0.;reaction=np.zeros(3);maxdepth=0.
    if not guides:return force,heat,energy,dict(reaction_N=reaction,penetration_m=0.)
    points,maps=w.kinematics(m,q)[3:];nodes,weights=quadrature_rule(order)
    for i in range(m.cells):
        h,hp,b=w.reference_element(m,q[6],i)
        gradient=(points[i+1]-points[i])/h
        for node,weight in zip(nodes,weights):
            z=(node+1)/2;measure=weight*h/2;p=(1-z)*points[i]+z*points[i+1]
            spatial=(1-z)*maps[i]+z*maps[i+1];material=spatial.copy();material[:,6]+=(1-b-z*hp)*gradient
            for guide in guides:
                delta=p-np.array(guide.center);distance=np.linalg.norm(delta);depth=guide.radius+m.diameter/2-distance
                if depth<=0:continue
                if distance<1e-10:raise ValueError('Guide center intersection has undefined normal; reject/refine geometry')
                normal=delta/distance;load=guide.stiffness*depth*measure;elastic=load*normal
                value=.5*guide.stiffness*depth**2*measure;energy+=value
                force+=spatial.T@elastic;force[6]-=value*hp/h
                velocity=material@v;tangent=velocity-normal*(normal@velocity)
                sliding=-guide.friction*load*tangent/np.sqrt(tangent@tangent+guide.speed_regularization**2)
                force+=material.T@sliding;heat-=float(sliding@velocity);reaction-=elastic+sliding;maxdepth=max(maxdepth,float(depth))
    return force,float(heat),float(energy),dict(reaction_N=reaction,penetration_m=maxdepth)


@dataclass(frozen=True)
class Environment:
    base: object
    guides: tuple = ()
    order: int = 8
    material_drag: float = 0.

    def __post_init__(self):
        if type(self.material_drag) not in (float,int) or not np.isfinite(self.material_drag) or self.material_drag<0:raise ValueError('Passive material drag')
        if not isinstance(self.guides,tuple) or not all(isinstance(g,Sphere) for g in self.guides) or self.order not in (4,8,16,32):raise ValueError('Explicit guide configuration')

    @property
    def mechanical(self):return self.base.mechanical

    def evaluate(self,q,v):
        f,h,u=self.base.evaluate(q,v);extra,heat,value,_=evaluate(self.mechanical,q,v,self.guides,self.order)
        f+=extra;f[6]-=self.material_drag*v[6]
        return f,h+heat+self.material_drag*v[6]**2,u+value

    def __call__(self,q,v):
        f,h,_=self.evaluate(q,v);return f,h

    def potential(self,q):return self.base.potential(q)+evaluate(self.mechanical,q,np.zeros(self.mechanical.size),self.guides,self.order)[2]
