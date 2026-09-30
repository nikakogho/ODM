"""Prospective local-error allocation for fixed-material free-body diagnostics.

Not a physical accuracy claim or a default. At tolerance 1e-6, positions and
angles use 1e-8, velocities 1e-6, guide spin rate 1e-4 rad/s, and electrical/
heat states 1e-8. End-to-end refinement and original output gates still apply.
"""
import numpy as np
from experiments import variational_ports as ports
from scripts import n09_rolling_guide as rolling


def allocate(m,env,state,fixed,origin,tolerance):
    if type(env) is not rolling.Environment or state.mode not in ('both','brake') or fixed or m.mechanical.lower_mass or m.mechanical.swivel_mass:
        raise ValueError('Free-pose, fixed-material finite-guide scope required')
    if not 1e-11<=tolerance<=1e-6:raise ValueError('Bounded numerical tolerance')
    system=ports.Sticking(m.mechanical,np.asarray(state.q),np.asarray(state.v),brake=True,clutch=state.mode=='both',fixed=())
    active=system.active;n=len(active)
    if np.shape(origin)!=(2*n+13,) or not np.all(np.isfinite(origin)):raise ValueError('Exact finite owned interval layout')
    scales=np.full(len(origin),.01);scales[n:2*n]=1.
    scales[n+list(active).index(m.mechanical.guide_index)]=100.
    return tolerance*scales
