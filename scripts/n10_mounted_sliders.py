"""One housing with independently moving internal sliders; no duplicate body.

Extends the verified one-slider mechanics for asymmetric caliper integration.
Locked relative coordinates are explicit constraints, not velocity resets.
"""
from dataclasses import dataclass
import numpy as np
from scripts import n10_mounted_slider as single


@dataclass(frozen=True)
class Assembly:
    members: tuple

    def __post_init__(self):
        if not isinstance(self.members,tuple) or not 1<=len(self.members)<=4 or not all(isinstance(p,single.Parameters) for p in self.members):raise ValueError('One to four explicitly owned sliders required')
        p=self.members[0]
        if any((q.housing_mass,q.housing_inertia)!=(p.housing_mass,p.housing_inertia) for q in self.members):raise ValueError('Exactly one shared housing mass/inertia required')


def system(assembly,R,x,velocity,forces,*,gravity=(0.,0.,0.),force_world=(0.,0.,0.),torque_world=(0.,0.,0.)):
    ps=assembly.members;n=len(ps);x=np.asarray(x,dtype=float);v=np.asarray(velocity,dtype=float);f=np.asarray(forces,dtype=float);g=np.asarray(gravity,dtype=float);F=np.asarray(force_world,dtype=float);T=np.asarray(torque_world,dtype=float);R=np.asarray(R,dtype=float)
    if x.shape!=(n,) or v.shape!=(6+n,) or f.shape!=(n,) or any(a.shape!=(3,) for a in (g,F,T)) or not np.all(np.isfinite(np.r_[x,v,f,g,F,T])):raise ValueError('Finite matched shared mechanics inputs required')
    p=ps[0];M=np.zeros((6+n,6+n));M[:3,:3]=p.housing_mass*np.eye(3);M[3:6,3:6]=p.housing_inertia
    load=np.r_[p.housing_mass*g+F,R.T@T,f];bias=np.zeros(6+n);omega=v[3:6];bias[3:6]=np.cross(omega,np.asarray(p.housing_inertia)@omega)
    geometry=[]
    for i,p in enumerate(ps):
        r,axis,j,_=single.geometry(p,R,x[i]);J=np.zeros((3,6+n));J[:,:6]=j[:,:6];J[:,6+i]=j[:,6]
        convective=R@(np.cross(omega,np.cross(omega,r))+2*np.cross(omega,axis)*v[6+i])
        M+=p.moving_mass*J.T@J;load+=p.moving_mass*J.T@g;bias+=p.moving_mass*J.T@convective;geometry.append((r,J))
    return M,load-bias,geometry


def acceleration(assembly,R,x,velocity,forces,*,locked=(),**kwargs):
    if not isinstance(locked,tuple) or len(set(locked))!=len(locked) or any(type(i) is not int or not 0<=i<len(assembly.members) for i in locked):raise ValueError('Explicit unique relative-coordinate constraints required')
    if any(velocity[6+i]!=0. for i in locked):raise ValueError('Cannot lock a moving piston without an impact/energy transition')
    M,load,_=system(assembly,R,x,velocity,forces,**kwargs);active=[i for i in range(len(load)) if i-6 not in locked];a=np.zeros(len(load));a[active]=np.linalg.solve(M[np.ix_(active,active)],load[active])
    return a,(M@a-load)[6:]


def totals(assembly,X,R,x,velocity,gravity=(0.,0.,0.)):
    n=len(assembly.members);v=np.asarray(velocity);X=np.asarray(X);R=np.asarray(R);g=np.asarray(gravity);M,_,geometry=system(assembly,R,x,v,np.zeros(n),gravity=g)
    p=assembly.members[0];first=p.housing_mass*X;P=p.housing_mass*v[:3];L=np.cross(X,P)+R@np.asarray(p.housing_inertia)@v[3:6]
    for p,(r,J) in zip(assembly.members,geometry):
        point=X+R@r;momentum=p.moving_mass*J@v;first+=p.moving_mass*point;P+=momentum;L+=np.cross(point,momentum)
    return float(.5*v@M@v-g@first),P,L,first
