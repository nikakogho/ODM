"""Opt-in exact constrained response for the supported brake-held yaw case.

Variable active mass is solved anew. The material-coordinate variational
reaction keeps kinetic, potential and mass-rate derivatives. No tension-times-
radius substitute, fixed-yaw shortcut, changed force or missing heat port.
"""
from contextlib import contextmanager
import numpy as np
from numba import njit
from experiments import variational_winding as w,variational_compiled as compiled
from work import n09_swivel_held_jacobian as tangent
from scripts import n09_swivel_body as swivel


def applicable(system):
    m=system.m;expected=(0,2,3,4,5,m.size-8,m.size-6,m.size-5,m.size-4,m.size-3)
    return bool(m.swivel_mass and m.person_mass and not m.lower_mass and system.brake and not system.clutch and system.fixed==expected)


@njit(cache=False)
def evaluate(m,q,v,force,active):
    eps=1e-25;vc=v.astype(np.complex128)
    mass=compiled.mass(m,q.astype(np.complex128)+1j*eps*vc)
    M=mass.real[active,:][:,active];f=force+tangent.conservative(m,q)
    R,_=w.rotation(q[3:6]);_,yaw=swivel.local_point(m,q,m.swivel_center)
    bprime=m.swivel_mass*(R@np.cross(np.asarray(m.swivel_axis),yaw))[1]
    f[1]-=bprime*v[m.swivel_index]**2
    acceleration=np.linalg.solve(M,f[active])
    z=q.astype(np.complex128);z[6]+=1j*eps
    grad6=w.kinetic(m,z,vc).imag/eps;du6=w.potential(m,z).imag/eps
    mdot_v6=(mass[6]@vc).imag/eps
    reaction=(mass[6,active].real@acceleration-force[6]+du6-grad6+mdot_v6)*w.winding_radius(m,q[6])
    return acceleration,reaction


_installed=False


@contextmanager
def installed():
    from experiments import variational_ports as ports
    global _installed
    if _installed:raise RuntimeError('Nested swivel-response hook unsupported')
    old=ports.Sticking.response;counts=dict(calls=0)
    def response(system,z,u,force=None,backend='reference'):
        if backend!='compiled' or not applicable(system):return old(system,z,u,force,backend)
        q=system.expand(z);v=system.mapping(z)@u;w.validate(system.m,q,v)
        if v[6]!=0 or np.any(v[list(system.fixed)]):raise ValueError('Supported velocity contract changed')
        force=np.zeros(system.m.size) if force is None else np.asarray(force,dtype=float)
        if force.shape!=(system.m.size,) or not np.all(np.isfinite(force)):raise ValueError('Finite full physical force required')
        acc,reaction=evaluate(compiled.parameters(system.m),q,v,force,system.active);counts['calls']+=1
        if not np.all(np.isfinite(acc)) or not np.isfinite(reaction):raise ValueError('Finite supported response required')
        return acc,dict(brake=float(reaction))
    ports.Sticking.response=response;_installed=True
    try:yield counts
    finally:ports.Sticking.response=old;_installed=False
