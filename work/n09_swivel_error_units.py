"""Explicit experimental held-yaw solver units, never output acceptance limits.

At rtol 1e-7: position/angle 1e-9, ordinary velocity 1e-7, guide spin rate
1e-4, electrical/heat 1e-9. Yaw rate is ordinary (1e-7), not guide spin.
Same allocation family as the existing held-guide adapter, but separately
qualified for yaw. A scoped hook is used before promoting a common option.
"""
from contextlib import contextmanager
import numpy as np


def allocate(mm,active,tolerance):
    if not mm.swivel_mass or mm.guide_index not in active or mm.swivel_index not in active or not 1e-11<=tolerance<=1e-6:raise ValueError('Owned free yaw/spin and bounded tolerance required')
    n=len(active);values=np.full(2*n+13,tolerance*.01);values[n:2*n]=tolerance
    values[n+list(active).index(mm.guide_index)]=1000*tolerance
    return values


_installed=False


@contextmanager
def installed(mm,active):
    from scripts import n05_stiff_interval as stiff
    global _installed
    if _installed:raise RuntimeError('Nested error-unit hook unsupported')
    old=stiff.solve_ivp;stats=dict(calls=0)
    def solve(*args,**kwargs):
        if np.shape(args[2])!=(2*len(active)+13,) or not np.isscalar(kwargs['atol']) or kwargs['atol']!=kwargs['rtol']*.01:raise ValueError('Exact original uniform interval allocation required')
        stats.update(calls=stats['calls']+1,adapter_requested_atol=kwargs['atol'],actual_atol=allocate(mm,active,kwargs['rtol']).tolist())
        return old(*args,**{**kwargs,'atol':np.array(stats['actual_atol'])})
    _installed=True;stiff.solve_ivp=solve
    try:yield stats
    finally:stiff.solve_ivp=old;_installed=False
