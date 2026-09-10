"""Experimental finite-thickness segment contact, no transport integration claim.

Symmetric point-to-segment quadrature over reference arc length. A penalty
coefficient has units N/m^2; it is not a calibrated HMPE contact law. Exact
coincident centerlines have no unique normal and are rejected, not kicked apart.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from simulation.src.odm_sim.stage12a2_energy_ports import finite


@dataclass(frozen=True)
class Model:
    diameter: float = .005
    stiffness: float = 100000.
    damping: float = 10.
    order: int = 8

    def __post_init__(self):
        finite(self.diameter,'diameter',positive=True)
        finite(self.stiffness,'contact stiffness per length',positive=True)
        finite(self.damping,'contact damping per length',nonnegative=True)
        if type(self.order) is not int or self.order not in (2,4,8,16):raise ValueError('Contact quadrature order')


@lru_cache(maxsize=4)
def quadrature(order):
    x,w=np.polynomial.legendre.leggauss(order)
    return (x+1)/2,w/2


def pair(m,p,v,reference_lengths):
    """Two independent segments, endpoint order A0,A1,B0,B1."""
    p=np.asarray(p,dtype=float);v=np.asarray(v,dtype=float)
    if p.shape!=(4,3) or v.shape!=p.shape or not np.all(np.isfinite(p)) or not np.all(np.isfinite(v)):
        raise ValueError('Four finite spatial endpoints required')
    if len(reference_lengths)!=2:raise ValueError('Two reference lengths required')
    for h in reference_lengths:finite(h,'reference length',positive=True)
    edges=(p[1]-p[0],p[3]-p[2]);squared=[float(x@x) for x in edges]
    if min(squared)<=1e-24:raise ValueError('Collapsed contact segment')
    force=np.zeros_like(p);energy=heat=0.;contacts=0
    points,weights=quadrature(m.order)
    for first,second,h in ((0,2,reference_lengths[0]),(2,0,reference_lengths[1])):
        edge=p[second+1]-p[second];square=float(edge@edge)
        for a,weight in zip(points,weights):
            x=(1-a)*p[first]+a*p[first+1]
            b=float(np.clip((x-p[second])@edge/square,0.,1.))
            offset=x-((1-b)*p[second]+b*p[second+1]);distance=float(np.linalg.norm(offset))
            penetration=m.diameter-distance
            if penetration<=0:continue
            if distance<=1e-12:raise ValueError('Coincident centerlines have undefined contact normal')
            normal=offset/distance
            speed=(1-a)*v[first]+a*v[first+1]-(1-b)*v[second]-b*v[second+1]
            vn=float(speed@normal);spring=m.stiffness*penetration
            load=max(0.,spring-m.damping*vn);measure=.5*h*weight
            f=measure*load*normal
            force[first]+=(1-a)*f;force[first+1]+=a*f
            force[second]-=(1-b)*f;force[second+1]-=b*f
            energy+=.5*measure*m.stiffness*penetration**2
            heat+=measure*(load-spring)*(-vn);contacts+=1
    return dict(force=force,energy=float(energy),loss=float(heat),samples=contacts)


def cable(m,p,v,h):
    """Nearest nonlocal segment per quadrature point, avoiding mesh duplicates.

    Adjacent material within two diameters is excluded from self-contact. This
    explicit local-neighborhood omission needs a curvature/contact envelope.
    """
    p=np.asarray(p,dtype=float);v=np.asarray(v,dtype=float)
    finite(h,'uniform reference cell length',positive=True)
    if p.ndim!=2 or p.shape[1]!=3 or p.shape!=v.shape or len(p)<3 or not np.all(np.isfinite(p)) or not np.all(np.isfinite(v)):
        raise ValueError('Finite spatial cable required')
    edges=np.diff(p,axis=0);square=np.sum(edges*edges,axis=1)
    if np.any(square<=1e-24):raise ValueError('Collapsed contact segment')
    lower=np.minimum(p[:-1],p[1:]);upper=np.maximum(p[:-1],p[1:]);force=np.zeros_like(p)
    energy=loss=0.;pairs=set();points,weights=quadrature(m.order)
    for i in range(len(p)-1):
        for a,weight in zip(points,weights):
            x=(1-a)*p[i]+a*p[i+1];best=None
            for j in range(len(p)-1):
                if abs(j-i)<=1 or (abs(j-i)-1)*h<2*m.diameter:continue
                if np.any(x<lower[j]-m.diameter) or np.any(x>upper[j]+m.diameter):continue
                b=float(np.clip((x-p[j])@edges[j]/square[j],0.,1.))
                offset=x-p[j]-b*edges[j];distance=float(np.linalg.norm(offset))
                if distance<m.diameter and (best is None or distance<best[0]):best=(distance,j,b,offset)
            if best is None:continue
            distance,j,b,offset=best
            if distance<=1e-12:raise ValueError('Coincident centerlines have undefined contact normal')
            normal=offset/distance;speed=(1-a)*v[i]+a*v[i+1]-(1-b)*v[j]-b*v[j+1]
            vn=float(speed@normal);penetration=m.diameter-distance;spring=m.stiffness*penetration
            load=max(0.,spring-m.damping*vn);measure=.5*h*weight;f=measure*load*normal
            force[i]+=(1-a)*f;force[i+1]+=a*f;force[j]-=(1-b)*f;force[j+1]-=b*f
            energy+=.5*measure*m.stiffness*penetration**2;loss+=measure*(load-spring)*(-vn)
            pairs.add(tuple(sorted((i,j))))
    return dict(force=force,energy=float(energy),loss=float(loss),pairs=len(pairs))
