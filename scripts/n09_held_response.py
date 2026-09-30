"""Exact held-brake/fixed-attitude mechanical response without a free solve.

The active mass matrix is constant in this scope. The material-coordinate
reaction retains its full variational kinetic/potential derivatives; it is
not approximated as line tension times radius. Other regimes are rejected.
"""
import numpy as np
from contextlib import contextmanager
from numba import njit
from experiments import variational_winding as w,variational_compiled as compiled


def applicable(system):
    m=system.m
    return system.brake and not system.clutch and m.lower_mass==0 and not m.swivel_mass and {3,4,5,*range(m.size-5,m.size-2)}.issubset(system.fixed) and m.person_mass>0


@njit(cache=False)
def evaluate(m,q,v,force,active,inverse):
    gravity=np.asarray(m.gravity);du=np.zeros(m.size);R,_=w.rotation(q[3:6]);point=q[:3]+R@w.outlet_local(m,q[6])
    for i in range(m.cells):
        h,_,_=w.reference_element(m,q[6],i);start=7+3*i;end=q[start:start+3];edge=end-point;length=np.sqrt(edge@edge);load=np.zeros(3)
        if length>h:load=m.ea*(length/h-1)*edge/length
        du[start:start+3]+=load-.5*m.density*h*gravity
        if i>0:du[start-3:start]-=load+.5*m.density*h*gravity
        point=end
    du[7+3*(m.cells-1):10+3*(m.cells-1)]-=m.hook_mass*gravity
    du[:3]=-(m.dry_mass+m.hook_mass+m.density*m.total_length)*gravity
    du[m.size-8:m.size-5]=-m.person_mass*gravity
    for i in range(m.cells):du[:3]-=du[7+3*i:10+3*i]
    acceleration=inverse@(force-du)[active]
    eps=1e-25;vc=v.astype(np.complex128);z=q.astype(np.complex128);z[6]+=1j*eps
    grad6=w.kinetic(m,z,vc).imag/eps;du6=w.potential(m,z).imag/eps
    mass=compiled.mass(m,q.astype(np.complex128)+1j*eps*vc)
    mdot_v6=(mass[6]@vc).imag/eps
    residual6=mass[6,active].real@acceleration-force[6]+du6-grad6+mdot_v6
    return acceleration,residual6*w.winding_radius(m,q[6])


class Prepared:
    def __init__(self,system):
        if not applicable(system):raise ValueError('Held brake, open clutch, fixed body attitudes required')
        self.system=system;self.active=system.active;self.params=compiled.parameters(system.m)
        self.M=w.mass(system.m,system.reference)[np.ix_(self.active,self.active)];self.inverse=np.linalg.inv(self.M)
        self.reference=system.reference.copy()

    def response(self,z,u,force):
        s=self.system;q=s.expand(z);v=s.mapping(z)@u
        if not applicable(s) or not np.array_equal(s.reference,self.reference):raise ValueError('Prepared held response contract changed')
        if v[6]!=0 or np.any(v[list(s.fixed)]!=0):raise ValueError('Fixed-coordinate contract changed')
        force=np.zeros(s.m.size) if force is None else np.asarray(force,dtype=float)
        if force.shape!=(s.m.size,) or not np.all(np.isfinite(force)):raise ValueError('Finite full force vector required')
        w.validate(s.m,q,v)
        acceleration,reaction=evaluate(self.params,q,v,np.asarray(force,dtype=float),self.active,self.inverse)
        if not np.all(np.isfinite(acceleration)) or not np.isfinite(reaction):raise ValueError('Finite held response required')
        return acceleration,dict(brake=float(reaction))


_installed=False


@contextmanager
def installed():
    """Explicit, reversible, single-thread diagnostic hook; other modes unchanged."""
    from experiments import variational_ports as ports
    global _installed
    if _installed:raise RuntimeError('Nested held-response hook unsupported')
    original=ports.Sticking.response
    def response(system,z,u,force=None,backend='reference'):
        if backend!='compiled' or not applicable(system):return original(system,z,u,force,backend)
        if not hasattr(system,'_n09_held_response'):system._n09_held_response=Prepared(system)
        return system._n09_held_response.response(z,u,force)
    _installed=True;ports.Sticking.response=response
    try:yield
    finally:ports.Sticking.response=original;_installed=False
