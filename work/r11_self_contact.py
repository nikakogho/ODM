"""Experimental finite-thickness segment contact, no transport integration claim.

Symmetric point-to-segment quadrature over reference arc length. A penalty
coefficient has units N/m^2; it is not a calibrated HMPE contact law. Exact
coincident centerlines have no unique normal and are rejected, not kicked apart.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from numba import njit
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


def cable(m,p,v,h,*,compiled=False):
    """Nearest nonlocal segment per quadrature point, avoiding mesh duplicates.

    Adjacent material within two diameters is excluded from self-contact. This
    explicit local-neighborhood omission needs a curvature/contact envelope.
    """
    p=np.asarray(p,dtype=float);v=np.asarray(v,dtype=float)
    finite(h,'uniform reference cell length',positive=True)
    if p.ndim!=2 or p.shape[1]!=3 or p.shape!=v.shape or len(p)<3 or not np.all(np.isfinite(p)) or not np.all(np.isfinite(v)):
        raise ValueError('Finite spatial cable required')
    points,weights=quadrature(m.order)
    result=(cable_compiled if compiled else cable_raw)(p,v,h,m.diameter,m.stiffness,m.damping,points,weights)
    return dict(force=result[0],energy=result[1],loss=result[2],pairs=result[3])


@njit(cache=True)
def capsule_bounds(start,direction,other,edge,radius):
    """Exact parameter support of a segment inside another segment's capsule."""
    square=np.dot(edge,edge);b0=np.dot(start-other,edge)/square;b1=np.dot(direction,edge)/square
    cuts=[0.,1.]
    if abs(b1)>1e-15:
        for level in (0.,1.):
            a=(level-b0)/b1
            if 0.<a<1.:cuts.append(a)
    cuts.sort();bounds=[]
    for k in range(len(cuts)-1):
        lo=cuts[k];hi=cuts[k+1];mid=(lo+hi)/2;b=b0+b1*mid
        if b<=0.:offset=start-other;delta=direction
        elif b>=1.:offset=start-other-edge;delta=direction
        else:offset=start-other-b0*edge;delta=direction-b1*edge
        aa=np.dot(delta,delta);bb=2*np.dot(offset,delta);cc=np.dot(offset,offset)-radius*radius
        if aa<=1e-24:
            if cc<0.:bounds.append(lo);bounds.append(hi)
        else:
            discriminant=bb*bb-4*aa*cc
            if discriminant>0.:
                root=np.sqrt(discriminant);left=max(lo,(-bb-root)/(2*aa));right=min(hi,(-bb+root)/(2*aa))
                if right>left:bounds.append(left);bounds.append(right)
    return bounds


def cable_raw(p,v,h,diameter,stiffness,damping,points,weights):
    edges=p[1:]-p[:-1];square=np.sum(edges*edges,axis=1)
    if np.any(square<=1e-24):raise ValueError('Collapsed contact segment')
    chord=p[-1]-p[0];size=np.sqrt(np.dot(chord,chord))
    if size>0.:
        projection=p@chord/size
        if np.all(projection[1:]-projection[:-1]>diameter+1e-12):
            return np.zeros_like(p),0.,0.,0
    lower=np.minimum(p[:-1],p[1:]);upper=np.maximum(p[:-1],p[1:]);force=np.zeros_like(p)
    energy=loss=0.;pairs=set()
    for i in range(len(p)-1):
        bounds=[0.,1.]
        for j in range(len(p)-1):
            if abs(j-i)<=1 or (abs(j-i)-1)*h<2*diameter:continue
            if np.any(lower[i]>upper[j]+diameter) or np.any(lower[j]>upper[i]+diameter):continue
            for value in capsule_bounds(p[i],edges[i],p[j],edges[j],diameter):bounds.append(value)
        if len(bounds)==2:continue
        bounds.sort();sample_points=[];sample_weights=[]
        for interval in range(len(bounds)-1):
            lo=bounds[interval];hi=bounds[interval+1]
            if hi-lo<=1e-14:continue
            for index in range(len(points)):
                sample_points.append(lo+(hi-lo)*points[index]);sample_weights.append((hi-lo)*weights[index])
        for sample in range(len(sample_points)):
            a=sample_points[sample];weight=sample_weights[sample]
            x=(1-a)*p[i]+a*p[i+1];best_distance=diameter;best_j=-1;best_b=0.;best_offset=np.zeros(3)
            for j in range(len(p)-1):
                if abs(j-i)<=1 or (abs(j-i)-1)*h<2*diameter:continue
                if np.any(x<lower[j]-diameter) or np.any(x>upper[j]+diameter):continue
                b=max(0.,min(1.,float((x-p[j])@edges[j]/square[j])))
                offset=x-p[j]-b*edges[j];distance=float(np.linalg.norm(offset))
                if distance<best_distance:best_distance=distance;best_j=j;best_b=b;best_offset=offset
            if best_j<0:continue
            distance=best_distance;j=best_j;b=best_b;offset=best_offset
            if distance<=1e-12:raise ValueError('Coincident centerlines have undefined contact normal')
            normal=offset/distance;speed=(1-a)*v[i]+a*v[i+1]-(1-b)*v[j]-b*v[j+1]
            vn=float(speed@normal);penetration=diameter-distance;spring=stiffness*penetration
            load=max(0.,spring-damping*vn);measure=.5*h*weight;f=measure*load*normal
            force[i]+=(1-a)*f;force[i+1]+=a*f;force[j]-=(1-b)*f;force[j+1]-=b*f
            energy+=.5*measure*stiffness*penetration**2;loss+=measure*(load-spring)*(-vn)
            pairs.add((min(i,j),max(i,j)))
    return force,float(energy),float(loss),len(pairs)


cable_compiled=njit(cache=True)(cable_raw)


@njit(cache=True)
def minimum_distance_raw(p,h,diameter):
    chord=p[-1]-p[0];size=np.sqrt(np.dot(chord,chord))
    if size>0.:
        projection=p@chord/size
        if np.all(projection[1:]-projection[:-1]>diameter+1e-12):return diameter
    result=1e30;n=len(p)-1
    for i in range(n):
        for j in range(i+2,n):
            if (j-i-1)*h<2*diameter:continue
            u=p[i+1]-p[i];v=p[j+1]-p[j];w=p[i]-p[j]
            aa=np.dot(u,u);bb=np.dot(u,v);cc=np.dot(v,v);dd=np.dot(u,w);ee=np.dot(v,w)
            if min(aa,cc)<=1e-24:return 0.
            det=aa*cc-bb*bb
            if det>1e-14*aa*cc:
                s=(bb*ee-cc*dd)/det;t=(aa*ee-bb*dd)/det
                if 0.<=s<=1. and 0.<=t<=1.:
                    d=w+s*u-t*v;result=min(result,np.sqrt(np.dot(d,d)))
            for s in (0.,1.):
                t=max(0.,min(1.,(ee+s*bb)/cc));d=w+s*u-t*v;result=min(result,np.sqrt(np.dot(d,d)))
            for t in (0.,1.):
                s=max(0.,min(1.,(t*bb-dd)/aa));d=w+s*u-t*v;result=min(result,np.sqrt(np.dot(d,d)))
    return min(diameter,result)
