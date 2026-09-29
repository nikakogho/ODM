"""Prospective solver-error units for a held loaded-guide investigation.

This changes numerical error allocation, never force laws or acceptance gates.
Explicit opt-in in the common interval adapter; not a default or a qualified
general-purpose allocation. Source-matched comparisons remain required.
"""
import numpy as np
from scripts import n09_held_tangent as tangent,n09_rolling_guide as rolling


def held_guide(m,env,state,fixed,origin,tolerance):
    if type(env) is not rolling.Environment or not tangent.applicable(m,env,state,fixed):raise ValueError('Held-guide numerical scale scope')
    if not 1e-11<=tolerance<=1e-6:raise ValueError('Bounded numerical tolerance')
    system=tangent.ports.Sticking(m.mechanical,np.asarray(state.q),np.asarray(state.v),clutch=True,brake=True,fixed=fixed)
    active=system.active;n=len(active)
    if len(origin)!=2*n+13:raise ValueError('Exact owned interval layout')
    scales=np.full(len(origin),.01)
    scales[n:2*n]=1.
    # A 1e-3 rad/s guide error corresponds to ~3e-5 m/s at this rim.
    # The end-to-end 0.005 m/s and force/energy limits remain independent.
    for j,index in enumerate(active):
        if index==m.mechanical.guide_index:scales[n+j]=1000.
    return tolerance*scales
