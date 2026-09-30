"""Exact rigid housing plus one mounted axial moving mass mechanics kernel.

Housing mass/inertia EXCLUDE the moving mass. World translation and body-frame
angular velocity share a 7x7 mass matrix with the relative slider coordinate.
This is a coupling primitive, not a pneumatic or whole-device integration.
"""
from dataclasses import dataclass
import numpy as np


def skew(x):
    a,b,c=x;return np.array([[0.,-c,b],[c,0.,-a],[-b,a,0.]])


@dataclass(frozen=True)
class Parameters:
    housing_mass: float
    housing_inertia: tuple
    moving_mass: float
    offset_body: tuple
    axis_body: tuple

    def __post_init__(self):
        if any(type(v) not in (float,int) or not np.isfinite(v) or v<=0 for v in (self.housing_mass,self.moving_mass)):raise ValueError('Positive separately owned masses required')
        I=np.asarray(self.housing_inertia,dtype=float);a=np.asarray(self.offset_body,dtype=float);n=np.asarray(self.axis_body,dtype=float)
        if I.shape!=(3,3) or a.shape!=(3,) or n.shape!=(3,) or not np.all(np.isfinite(np.r_[I.ravel(),a,n])):raise ValueError('Finite explicit inertia/offset/axis required')
        if np.max(abs(I-I.T))>1e-12 or min(np.linalg.eigvalsh(I))<=0 or abs(np.linalg.norm(n)-1)>1e-12:raise ValueError('Symmetric positive inertia and unit axis required')
        eigen=np.linalg.eigvalsh(I)
        if eigen[-1]>sum(eigen[:2])+1e-12:raise ValueError('Physically realizable rigid inertia required')


def geometry(p,R,x):
    R=np.asarray(R,dtype=float)
    if R.shape!=(3,3) or not np.all(np.isfinite(R)) or not np.isfinite(x) or np.max(abs(R.T@R-np.eye(3)))>1e-10 or abs(np.linalg.det(R)-1)>1e-10:raise ValueError('Proper rotation and finite stroke required')
    n=np.asarray(p.axis_body);r=np.asarray(p.offset_body)+x*n
    J=np.column_stack((np.eye(3),-R@skew(r),R@n))
    M=p.moving_mass*J.T@J;M[:3,:3]+=p.housing_mass*np.eye(3);M[3:6,3:6]+=np.asarray(p.housing_inertia)
    return r,n,J,M


def acceleration(p,R,x,velocity,internal_force,*,gravity=(0.,0.,0.),force_world=(0.,0.,0.),torque_world=(0.,0.,0.)):
    v=np.asarray(velocity,dtype=float);g=np.asarray(gravity,dtype=float);F=np.asarray(force_world,dtype=float);T=np.asarray(torque_world,dtype=float)
    if v.shape!=(7,) or any(a.shape!=(3,) for a in (g,F,T)) or not np.all(np.isfinite(np.r_[v,g,F,T,internal_force])):raise ValueError('Finite complete velocity and force ports required')
    r,n,J,M=geometry(p,R,x);R=np.asarray(R);omega=v[3:6]
    convective=R@(np.cross(omega,np.cross(omega,r))+2*np.cross(omega,n)*v[6])
    bias=p.moving_mass*J.T@convective;bias[3:6]+=np.cross(omega,np.asarray(p.housing_inertia)@omega)
    load=p.moving_mass*J.T@g;load[:3]+=p.housing_mass*g+F;load[3:6]+=R.T@T;load[6]+=internal_force
    return np.linalg.solve(M,load-bias)


def energy(p,position,R,x,velocity,gravity=(0.,0.,0.)):
    r,n,J,M=geometry(p,R,x);v=np.asarray(velocity);g=np.asarray(gravity);X=np.asarray(position)
    return float(.5*v@M@v-g@((p.housing_mass+p.moving_mass)*X+p.moving_mass*np.asarray(R)@r))


def momentum(p,position,R,x,velocity):
    r,n,J,M=geometry(p,R,x);v=np.asarray(velocity);R=np.asarray(R);X=np.asarray(position)
    particle_v=J@v;particle_r=X+R@r
    linear=p.housing_mass*v[:3]+p.moving_mass*particle_v
    angular=np.cross(X,p.housing_mass*v[:3])+R@np.asarray(p.housing_inertia)@v[3:6]+np.cross(particle_r,p.moving_mass*particle_v)
    return linear,angular
