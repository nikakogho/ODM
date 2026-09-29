"""Opt-in held-brake guide error units; not relaxed engineering acceptance.

At tolerance 1e-6: positions/angles 1e-8, velocities 1e-6, guide angular speed
1e-3 rad/s (3e-5 m/s at the nominal rim), electrical/heat states 1e-8.
"""
import numpy as np
from experiments import variational_ports as ports
from scripts import n09_brake_only_tangent as tangent


def allocate(m,env,state,fixed,origin,tolerance):
    if not tangent.applicable(m,env,state,fixed) or not 1e-11<=tolerance<=1e-6:raise ValueError('Guarded brake-only error scale')
    system=ports.Sticking(m.mechanical,np.asarray(state.q),np.asarray(state.v),brake=True,clutch=False,fixed=fixed);n=len(system.active)
    if np.shape(origin)!=(2*n+13,) or not np.all(np.isfinite(origin)):raise ValueError('Exact finite interval state')
    scales=np.full(len(origin),.01);scales[n:2*n]=1.;scales[n+list(system.active).index(m.mechanical.guide_index)]=1000.
    return tolerance*scales
