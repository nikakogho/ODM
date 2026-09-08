"""Optional compiled Hermite/ALE integration, with no fast-math relaxation.

The Python Hermite implementation remains the reference. Complex arithmetic
preserves the existing first-derivative complex-step contract. Real roots only
partition the tension-only integral, whose moving-boundary energy is zero.
"""
import numpy as np
from numba import njit
from . import r13_hermite_span as reference
from .stage12a2_energy_ports import EnergyError


@njit(cache=True,fastmath=False)
def tangent(p0,p1,t0,t1,h,u):
    return ((6*u*u-6*u)*p0+(3*u*u-4*u+1)*h*t0+(-6*u*u+6*u)*p1+(3*u*u-2*u)*h*t1)/h


@njit(cache=True,fastmath=False)
def partition(p0,p1,t0,t1,h):
    s0=tangent(p0,p1,t0,t1,h,0.).real
    s1=tangent(p0,p1,t0,t1,h,.5).real
    s2=tangent(p0,p1,t0,t1,h,1.).real
    coefficients=np.empty((3,3)); coefficients[0]=s0
    coefficients[2]=2*(s2-2*s1+s0); coefficients[1]=s2-s0-coefficients[2]
    polynomial=np.zeros(5)
    for axis in range(3):
        for i in range(3):
            for j in range(3): polynomial[i+j]+=coefficients[i,axis]*coefficients[j,axis]
    polynomial[0]-=1.; scale=max(1.,np.max(np.abs(polynomial))); degree=4
    while degree>0 and abs(polynomial[degree])<1e-14*scale: degree-=1
    points=np.empty(6); points[0]=0.; points[1]=1.; count=2
    if degree==1:
        root=-polynomial[0]/polynomial[1]
        if 0<root<1: points[count]=root; count+=1
    elif degree>1:
        companion=np.zeros((degree,degree),dtype=np.complex128)
        for i in range(degree-1): companion[i+1,i]=1.
        for i in range(degree): companion[i,-1]-=polynomial[i]/polynomial[degree]
        roots=np.linalg.eigvals(np.ascontiguousarray(companion[::-1,::-1]))
        for root in roots:
            if abs(root.imag)<1e-8 and 0<root.real<1: points[count]=root.real; count+=1
    return np.sort(points[:count]),polynomial,degree


@njit(cache=True,fastmath=False)
def kernel(p,t,g,d,a,b,da,db,density,ea,gravity,nodes,weights,velocity,full):
    cells=len(p)-1; n=g.shape[2]; h=(b-a)/cells; dh=(db-da)/cells
    mass=np.zeros((n,n),dtype=np.complex128) if full else np.zeros((0,0),dtype=np.complex128)
    kinetic=0j; potential=0j
    gv=np.zeros((cells+1,3),dtype=np.complex128); dv=gv.copy(); av=0j; bv=0j
    if not full:
        for k in range(cells+1):
            for axis in range(3):
                gv[k,axis]=np.dot(g[k,axis],velocity); dv[k,axis]=np.dot(d[k,axis],velocity)
        av=np.dot(da,velocity); bv=np.dot(db,velocity)
    hv=(bv-av)/cells
    for cell in range(cells):
        p0=p[cell]; p1=p[cell+1]; t0=t[cell]; t1=t[cell+1]
        for k in range(len(nodes)):
            u=nodes[k]; w=weights[k]
            h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u; h01=-2*u**3+3*u*u; h11=u**3-u*u
            position=h00*p0+h10*h*t0+h01*p1+h11*h*t1
            slope=tangent(p0,p1,t0,t1,h,u); fraction=(cell+u)/cells
            if full:
                geometric=h00*g[cell]+h01*g[cell+1]+h10*(h*d[cell]+np.outer(t0,dh))+h11*(h*d[cell+1]+np.outer(t1,dh))
                material=geometric-np.outer(slope,(1-fraction)*da+fraction*db)
                mass+=density*h*w*(material.T@material)
            else:
                speed=h00*gv[cell]+h01*gv[cell+1]+h10*(h*dv[cell]+t0*hv)+h11*(h*dv[cell+1]+t1*hv)-slope*((1-fraction)*av+fraction*bv)
                kinetic+=.5*density*h*w*np.dot(speed,speed)
            potential-=density*h*w*np.dot(gravity,position)
        points,polynomial,degree=partition(p0,p1,t0,t1,h)
        for index in range(len(points)-1):
            left=points[index]; right=points[index+1]
            if right-left<1e-14: continue
            middle=(left+right)/2; value=polynomial[degree]
            for j in range(degree-1,-1,-1): value=value*middle+polynomial[j]
            if value<=0: continue
            for k in range(len(nodes)):
                slope=tangent(p0,p1,t0,t1,h,left+(right-left)*nodes[k])
                strain=np.sqrt(np.dot(slope,slope))-1.
                potential+=.5*ea*h*(right-left)*weights[k]*strain*strain
    return mass,kinetic,potential


def integrals(positions,tangents,position_jacobians,tangent_jacobians,a,b,da,db,density,ea,gravity=(0.,0.,0.),order=8,velocity=None):
    p,t,g,d,da,db=reference.check(positions,tangents,position_jacobians,tangent_jacobians,a,b,da,db)
    if density<=0 or ea<=0 or not np.isfinite(density) or not np.isfinite(ea): raise EnergyError('positive compiled span density and EA required')
    gravity=np.asarray(gravity)
    if gravity.shape!=(3,) or not np.all(np.isfinite(gravity)): raise EnergyError('invalid compiled span gravity')
    if velocity is not None:
        velocity=np.asarray(velocity)
        if velocity.shape!=(g.shape[2],) or not np.all(np.isfinite(velocity)): raise EnergyError('invalid compiled span kinetic velocity')
    real=all(not np.iscomplexobj(x) for x in (p,t,g,d,a,b,da,db,gravity,velocity))
    arrays=[np.ascontiguousarray(x,dtype=np.complex128) for x in (p,t,g,d,da,db,gravity)]
    nodes,weights=reference.spatial.quadrature(order)
    v=np.zeros(g.shape[2],dtype=np.complex128) if velocity is None else np.ascontiguousarray(velocity,dtype=np.complex128)
    mass,kinetic,potential=kernel(*arrays[:4],complex(a),complex(b),arrays[4],arrays[5],density,ea,arrays[6],nodes,weights,v,velocity is None)
    result=mass if velocity is None else kinetic
    return (np.real(result),float(potential.real)) if real else (result,potential)
