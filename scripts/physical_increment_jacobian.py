"""Centered derivative estimates scaled to the physical, not increment, state.

Not an analytic Jacobian at nonsmooth constitutive transitions. The explicit
scale keeps perturbations resolvable after adding small solver increments to
large physical coordinates; refinement/parity tests still determine suitability.
"""
import numpy as np


def evaluate(rhs,time,increment,origin,relative_step=1e-6,characteristic_scales=None,absolute_steps=None):
    z=np.asarray(increment,dtype=float);base=np.asarray(origin,dtype=float)
    if z.ndim!=1 or len(z)==0 or base.shape!=z.shape or not np.all(np.isfinite(z+base)) or type(relative_step) not in (int,float) or not 1e-8<=relative_step<=1e-3:raise ValueError('Finite matching physical origin and bounded derivative scale')
    scales=np.ones_like(base) if characteristic_scales is None else np.asarray(characteristic_scales,dtype=float)
    if scales.shape!=base.shape or not np.all(np.isfinite(scales)) or np.any(scales<=0):raise ValueError('Positive finite characteristic scales matching the physical state required')
    steps=relative_step*np.maximum(scales,np.abs(base+z)) if absolute_steps is None else np.asarray(absolute_steps,dtype=float)
    if steps.shape!=base.shape or not np.all(np.isfinite(steps)) or np.any(steps<=0):raise ValueError('Positive finite absolute derivative steps required')
    columns=[]
    for i in range(len(z)):
        step=steps[i];delta=np.zeros_like(z);delta[i]=step
        column=(np.asarray(rhs(time,z+delta))-np.asarray(rhs(time,z-delta)))/(2*step)
        if column.ndim!=1 or not np.all(np.isfinite(column)):raise ValueError('Finite vector derivative required')
        columns.append(column)
    return np.column_stack(columns)
