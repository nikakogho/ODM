"""Centered derivative estimates scaled to the physical, not increment, state.

Not an analytic Jacobian at nonsmooth constitutive transitions. The explicit
scale keeps perturbations resolvable after adding small solver increments to
large physical coordinates; refinement/parity tests still determine suitability.
"""
import numpy as np


def evaluate(rhs,time,increment,origin,relative_step=1e-6):
    z=np.asarray(increment,dtype=float);base=np.asarray(origin,dtype=float)
    if z.ndim!=1 or len(z)==0 or base.shape!=z.shape or not np.all(np.isfinite(z+base)) or type(relative_step) not in (int,float) or not 1e-8<=relative_step<=1e-3:raise ValueError('Finite matching physical origin and bounded derivative scale')
    columns=[]
    for i in range(len(z)):
        step=relative_step*max(1.,abs(base[i]+z[i]));delta=np.zeros_like(z);delta[i]=step
        column=(np.asarray(rhs(time,z+delta))-np.asarray(rhs(time,z-delta)))/(2*step)
        if column.ndim!=1 or not np.all(np.isfinite(column)):raise ValueError('Finite vector derivative required')
        columns.append(column)
    return np.column_stack(columns)
