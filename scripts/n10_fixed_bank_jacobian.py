"""Same finite differences, skipping mass solves for independent columns.

For a fixed-housing bank only: gas mass/energy and pilot/wall/ledger stores
do not enter the mechanical inertia. Acceleration depends on q, v, current,
thermal fade and active pad positions/velocities. No physical RHS is changed.
This helper is used only by the stiff adapter's known capacity-friction law.
"""
import numpy as np


def mechanical_columns(model,physical,origin,fixed):
    if model.caliper_bank is None or model.pneumatic_mount is not None or not set(range(6))<=set(fixed):
        raise ValueError('Fixed-housing bank without moving-piston coupling required')
    n=physical.coordinate_count;start=len(origin)-model.caliper_bank.size
    thermal=0 if model.thermal is None else len(model.thermal.capacity_J_K)
    columns=set(range(2*n+3))
    columns.update(range(physical.thermal_start,physical.thermal_start+thermal))
    columns.update(start+j for i in model.caliper_bank.active_calipers for j in (7+8*i,8+8*i))
    if min(columns)<0 or max(columns)>=len(origin):raise ValueError('Matching physical bank layout required')
    return frozenset(columns)


def evaluate(full,rates,time,increment,steps,columns):
    z=np.asarray(increment);steps=np.asarray(steps)
    if z.ndim!=1 or steps.shape!=z.shape or not np.all(np.isfinite(z)) or not np.all(np.isfinite(steps)) or min(steps)<=0:
        raise ValueError('Finite increment and positive physical derivative steps required')
    if any(type(i) is not int or not 0<=i<len(z) for i in columns):raise ValueError('Valid mechanical column indices required')
    result=[]
    for i,step in enumerate(steps):
        delta=np.zeros_like(z);delta[i]=step;rhs=full if i in columns else rates
        col=(rhs(time,z+delta)-rhs(time,z-delta))/(2*step)
        if np.shape(col)!=z.shape or not np.all(np.isfinite(col)):raise ValueError('Finite square Jacobian required')
        result.append(col)
    return np.column_stack(result)
