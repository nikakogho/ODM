"""Analytical block-local derivatives for the experimental implicit runner."""
import numpy as np
from numba import njit


@njit(inline='always',cache=False)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


@njit(inline='always',cache=False)
def outer(a,b):
    result=np.empty((3,3))
    for i in range(3):
        for j in range(3): result[i,j]=a[i]*b[j]
    return result


@njit(inline='always',cache=False)
def mm(a,b):
    result=np.empty((3,3))
    for i in range(3):
        for j in range(3): result[i,j]=a[i,0]*b[0,j]+a[i,1]*b[1,j]+a[i,2]*b[2,j]
    return result


@njit(inline='always',cache=False)
def mv(a,b):
    result=np.empty(3)
    for i in range(3): result[i]=a[i,0]*b[0]+a[i,1]*b[1]+a[i,2]*b[2]
    return result


@njit(cache=False)
def evaluate(points,reference,ea,line_stiffness,contact_radius):
    count=len(reference); force=np.zeros_like(points); normals=np.zeros((count,3)); weights=np.zeros(count); N=np.zeros(count)
    axial=0.; normal_energy=0.
    for i in range(count):
        dx=points[i+1,0]-points[i,0]; dy=points[i+1,1]-points[i,1]; dz=points[i+1,2]-points[i,2]
        length=np.sqrt(dx*dx+dy*dy+dz*dz)
        if length<=1e-14: raise ValueError('collapsed cable interval')
        extension=max(0.,length-reference[i]); tension=ea/reference[i]*extension
        fx=tension*dx/length; fy=tension*dy/length; fz=tension*dz/length
        force[i,0]+=fx; force[i,1]+=fy; force[i,2]+=fz; force[i+1,0]-=fx; force[i+1,1]-=fy; force[i+1,2]-=fz
        axial+=.5*ea/reference[i]*extension**2
        denominator=dx*dx+dy*dy
        t=.5 if denominator<1e-28 else min(1.,max(0.,-(points[i,0]*dx+points[i,1]*dy)/denominator))
        rx=points[i,0]+t*dx; ry=points[i,1]+t*dy; radius=np.sqrt(rx*rx+ry*ry)
        if radius<1e-12: raise ValueError('contact axis singularity')
        weights[i]=t; normals[i,0]=rx/radius; normals[i,1]=ry/radius
        penetration=max(0.,contact_radius-radius); k=line_stiffness*reference[i]; N[i]=k*penetration
        normal_energy+=.5*k*penetration**2; fx=N[i]*normals[i,0]; fy=N[i]*normals[i,1]
        force[i,0]+=(1-t)*fx; force[i,1]+=(1-t)*fy; force[i+1,0]+=t*fx; force[i+1,1]+=t*fy
    return force,axial,normal_energy,normals,weights,N


@njit(cache=False)
def geometry(a,b,reference,stiffness,radius):
    d=b-a; dxy=d.copy(); dxy[2]=0.; axy=a.copy(); axy[2]=0.; denominator=dot(dxy,dxy)
    t=.5 if denominator<1e-28 else min(1.,max(0.,-dot(axy,dxy)/denominator))
    r=axy+t*dxy; rho=np.sqrt(dot(r,r)); n=r/rho
    dt=np.zeros((2,3))
    if 0<t<1 and denominator>=1e-28:
        dt[0]=(r-(1-t)*dxy)/denominator; dt[1]=-(r+t*dxy)/denominator
    dn=np.zeros((2,3,3)); plane=np.eye(3); plane[2,2]=0.; projection=(np.eye(3)-outer(n,n))/rho
    weights=np.array([1-t,t])
    for j in range(2): dn[j]=mm(projection,weights[j]*plane+outer(dxy,dt[j]))
    stiffness=stiffness*reference; N=stiffness*max(0.,radius-rho)
    return weights,n,dt,dn,N,stiffness


@njit(cache=False)
def add_block(band,edge,left,right,block):
    for a in range(3):
        for b in range(3):
            row=3*(edge+left)+a; column=3*(edge+right)+b
            band[5+row-column,column]+=block[a,b]


@njit(cache=False)
def conservative(points,reference,ea,stiffness,radius):
    band=np.zeros((11,points.size)); identity=np.eye(3)
    for i in range(len(reference)):
        d=points[i+1]-points[i]; length=np.sqrt(dot(d,d))
        if length>reference[i]:
            unit=d/length; H=ea/reference[i]*((1-reference[i]/length)*identity+reference[i]/length*outer(unit,unit))
            add_block(band,i,0,0,-H); add_block(band,i,0,1,H); add_block(band,i,1,0,H); add_block(band,i,1,1,-H)
        w,n,dt,dn,N,k=geometry(points[i],points[i+1],reference[i],stiffness,radius)
        if N<=0: continue
        for a in range(2):
            sign=-1. if a==0 else 1.
            for b in range(2):
                block=-k*w[a]*w[b]*outer(n,n)+N*(sign*outer(n,dt[b])+w[a]*dn[b])
                add_block(band,i,a,b,block)
    return band


@njit(cache=False)
def friction(old,delta,reference,stiffness,radius,mu,epsilon,timestep):
    mid=old+.5*delta; band=np.zeros((11,old.size)); identity=np.eye(3)
    for i in range(len(reference)):
        w,n,dt,dn,N,k=geometry(mid[i],mid[i+1],reference[i],stiffness,radius)
        if N<=0: continue
        vc=(w[0]*delta[i]+w[1]*delta[i+1])/timestep; P=identity-outer(n,n); tangent=mv(P,vc)
        speed=np.sqrt(dot(tangent,tangent)+epsilon**2); f=-mu*N*tangent/speed
        direction_derivative=identity/speed-outer(tangent,tangent)/speed**3
        for b in range(2):
            dnormal=.5*dn[b]
            dvc=w[b]/timestep*identity+.5*outer((delta[i+1]-delta[i])/timestep,dt[b])
            dvt=mm(P,dvc)-mm(outer(n,vc),dnormal)-dot(vc,n)*dnormal
            dN=-.5*k*w[b]*n
            df=-mu*(outer(tangent/speed,dN)+N*mm(direction_derivative,dvt))
            for a in range(2):
                sign=-1. if a==0 else 1.
                block=w[a]*df+.5*sign*outer(f,dt[b])
                add_block(band,i,a,b,block)
    return band
