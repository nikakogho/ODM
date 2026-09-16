"""Same nine-coordinate open inventory acceleration, compiled without fastmath.

Unpromoted optimization candidate; reference validation and public results stay
unchanged. This module does not replace global functions or saved backends.
"""
import numpy as np
from numba import njit
from scripts import carrier_material_port as reference
from scripts.compiled_interval_backend import injected

skew=njit(cache=False)(reference.reference.skew)
rotation=njit(cache=False)(injected(reference.reference.rotation,skew=skew))


def parameters(m):
    return np.array([m.dry_mass,*m.dry_inertia,m.density,m.total_length,m.core_radius,m.diameter,m.width,m.packing,m.drum_axial_inertia,m.motor_axial_inertia,m.gear_axial_inertia,*m.drum_center,*m.axis,*m.gravity])


@njit(cache=False)
def matrix(p,q):
    r,j=rotation(q[3:6]);omega=np.zeros((3,9),dtype=q.dtype);omega[:,3:6]=j;origin=np.zeros_like(omega);origin[:,:3]=np.eye(3)
    center=origin-skew(r@p[13:16].astype(q.dtype))@omega;axis=r@p[16:19].astype(q.dtype)
    stored=p[5]-q[6];alpha=p[7]**2/(4*p[8]*p[9]);radius=np.sqrt(p[6]**2+alpha*stored);rope_mass=p[4]*stored;axial=p[4]*(p[6]**2*stored+.5*alpha*stored**2);transverse=axial/2+rope_mass*p[8]**2/12
    inertia=r@np.diag(p[1:4]).astype(q.dtype)@r.T+transverse*(np.eye(3)-np.outer(axis,axis))
    value=p[0]*origin.T@origin+rope_mass*center.T@center+omega.T@inertia@omega
    port=axis@omega;port[6]+=1/radius;value+=(p[10]+axial)*np.outer(port,port)
    for i in range(2):
        port=axis@omega;port[7+i]+=1;value+=p[11+i]*np.outer(port,port)
    return value


@njit(cache=False)
def potential(p,q):
    r,_=rotation(q[3:6]);moment=p[0]*q[:3]+p[4]*(p[5]-q[6])*(q[:3]+r@p[13:16].astype(q.dtype))
    return -(p[19:22].astype(q.dtype)@moment)


@njit(cache=False)
def raw(p,q,v,force,active):
    mass=matrix(p,q);dm=np.empty((9,9,9));du=np.empty(9);eps=1e-25
    for k in range(9):
        z=q.astype(np.complex128);z[k]+=1j*eps;dm[:,:,k]=matrix(p,z).imag/eps;du[k]=potential(p,z).imag/eps
    mdot=np.zeros((9,9));gradient=np.zeros(9)
    for i in range(9):
        for j in range(9):
            for k in range(9):
                mdot[i,j]+=dm[i,j,k]*v[k];gradient[k]+=.5*v[i]*dm[i,j,k]*v[j]
    rhs=force-du+gradient-mdot@v;n=len(active);reduced=np.empty((n,n))
    for i in range(n):
        for j in range(n):reduced[i,j]=mass[active[i],active[j]]
    acc=np.zeros(9);acc[active]=np.linalg.solve(reduced,rhs[active])
    return acc,mass@acc-rhs,v@mass@acc+.5*v@mdot@v+du@v-v@force


def acceleration(m,q,v,force,active=None):
    reference.validate(m,q,v);q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);force=np.asarray(force,dtype=float)
    if force.shape!=(9,) or not np.all(np.isfinite(force)):raise ValueError('Nine finite generalized forces')
    active=np.arange(9) if active is None else np.asarray(active)
    if active.ndim!=1 or not np.issubdtype(active.dtype,np.integer) or len(set(active))!=len(active) or len(active)==0 or np.any((active<0)|(active>=9)) or np.any(v[np.setdiff1d(np.arange(9),active)]!=0):raise ValueError('Explicit unique active coordinates; constrained rates must vanish')
    acc,reaction,error=raw(parameters(m),q,v,force,active)
    return acc,dict(constraint_reaction=reaction,energy_identity_error=float(error))
