"""Exact partial-turn mass properties for a finite single-layer helical reel.

This geometric reference replaces a circumferentially averaged ring when
checking translating/rotating carrier inertia. It does not assume a compact
25 m package, multilayer crossovers, level-wind dynamics or a no-slip clutch.
"""
from dataclasses import dataclass
import math
import numpy as np
from .stage12a2_energy_ports import finite, EnergyError


def skew(v):
    x,y,z=v
    return np.array(((0.,-z,y),(z,0.,-x),(-y,x,0.)))


@dataclass(frozen=True)
class Helix:
    core_radius: float = .03
    width: float = .10
    diameter: float = .005
    pitch: float = .0051
    density: float = .015
    def __post_init__(self):
        for name in ('core_radius','width','diameter','pitch','density'):
            finite(getattr(self,name),name,positive=True)
        if self.width<=self.diameter or self.pitch<self.diameter: raise EnergyError('invalid helical winding clearance')
        if self.adjacent_turn_clearance<self.diameter: raise EnergyError('adjacent helical turns intersect')
    @property
    def radius(self): return self.core_radius+self.diameter/2
    @property
    def axial_per_radian(self): return self.pitch/(2*math.pi)
    @property
    def arc_per_radian(self): return math.hypot(self.radius,self.axial_per_radian)
    @property
    def capacity(self): return (self.width-self.diameter)*self.arc_per_radian/self.axial_per_radian
    @property
    def adjacent_turn_clearance(self):
        r=self.radius; b=self.axial_per_radian
        # For ordinary fine-pitch winding, the non-local distance minimum is
        # near one turn. Large pitch has no closer non-local minimum here.
        if r*r-b*b*1.5*math.pi<=0: return self.pitch
        lo=1.5*math.pi; hi=2*math.pi
        for _ in range(60):
            u=(lo+hi)/2
            if r*r*math.sin(u)+b*b*u<0: lo=u
            else: hi=u
        u=(lo+hi)/2
        return math.sqrt(2*r*r*(1-math.cos(u))+b*b*u*u)


def validate_length(model,length):
    finite(length,'wound material length',nonnegative=True)
    if length>model.capacity: raise EnergyError('finite helical reel overfilled')


def point(model,label):
    """Material centerline and unit material tangent in spool coordinates."""
    u=label/model.arc_per_radian; r=model.radius; b=model.axial_per_radian
    return (np.array((r*np.cos(u),r*np.sin(u),-(model.width-model.diameter)/2+b*u)),
            np.array((-r*np.sin(u),r*np.cos(u),b))/model.arc_per_radian)


def moments(model,length):
    """Integrals of 1, position, and position outer product over material mass."""
    validate_length(model,length)
    return raw_moments(model,length)


def raw_moments(model,length):
    """Analytic internal extension for complex-step differentiation.

    Public real states must go through validate_length before calling this.
    """
    r=model.radius; a=model.arc_per_radian; b=model.axial_per_radian; z=-(model.width-model.diameter)/2; u=length/a
    sine=np.sin(u); cosine=np.cos(u)
    # Avoid cancellation for a nearly empty reel by positive quadrature.
    if abs(u)<1e-3:
        nodes,weights=np.polynomial.legendre.leggauss(4)
        dtype=np.result_type(length,float); first=np.zeros(3,dtype=dtype); second=np.zeros((3,3),dtype=dtype)
        for x,w in zip(nodes,weights):
            p,_=point(model,length*(x+1)/2); weight=length*w/2
            first+=weight*p; second+=weight*np.outer(p,p)
    else:
        first=np.array((r*a*sine,r*a*(1-cosine),z*length+b*length*length/(2*a)))
        xx=r*r*(length/2+a*np.sin(2*u)/4); yy=r*r*(length/2-a*np.sin(2*u)/4)
        xy=r*r*a*sine*sine/2
        xz=r*a*(z*sine+b*(u*sine+cosine-1))
        yz=r*a*(z*(1-cosine)+b*(-u*cosine+sine))
        zz=z*z*length+z*b*length*length/a+b*b*length**3/(3*a*a)
        second=np.array(((xx,xy,xz),(xy,yy,yz),(xz,yz,zz)))
    return model.density*length,model.density*first,model.density*second


def kinetic_matrix(model,length,angle=0.,offset=(0.,0.,0.)):
    """Mass block for carrier V, carrier world Omega, and relative spool omega.

    Carrier frame is the reference world here; arbitrary overall rotation is
    an ordinary tensor transformation. The core/body inertia is not included.
    """
    finite(angle,'spool angle')
    if len(offset)!=3: raise EnergyError('spool offset needs three coordinates')
    for value in offset: finite(value,'spool offset')
    validate_length(model,length)
    return raw_kinetic_matrix(model,length,angle,offset)


def raw_kinetic_matrix(model,length,angle,offset):
    offset=np.asarray(offset); mass,first,second=raw_moments(model,length)
    c=np.cos(angle); s=np.sin(angle); rotation=np.array(((c,-s,0.),(s,c,0.),(0.,0.,1.)))
    first=rotation@first; second=rotation@second@rotation.T; axis=np.array((0.,0.,1.))
    center=mass*offset+first
    centered=second+np.outer(offset,first)+np.outer(first,offset)+mass*np.outer(offset,offset)
    result=np.zeros((7,7),dtype=np.result_type(length,angle,float)); result[:3,:3]=mass*np.eye(3)
    result[:3,3:6]=-skew(center); result[3:6,:3]=result[:3,3:6].T
    result[3:6,3:6]=np.trace(centered)*np.eye(3)-centered
    result[:3,6]=skew(axis)@first; result[6,:3]=result[:3,6]
    result[3:6,6]=axis*(offset@first+np.trace(second))-(np.outer(first,offset)+second)@axis
    result[6,3:6]=result[3:6,6]; result[6,6]=np.trace(second)-axis@second@axis
    return result
