"""Exact diagonal coordinate scaling of a stiff Newton system.

Physical increment z = scale * u. RHS, Jacobian, absolute error tolerances,
events and observations must all transform consistently. No physical law or
requested physical tolerance changes. The scaling is frozen per interval.
"""
import numpy as np
from scipy.linalg import matrix_balance


def prepare(J,coefficient):
    J=np.asarray(J,float)
    if J.ndim!=2 or J.shape[0]!=J.shape[1] or not np.all(np.isfinite(J)) or not np.isfinite(coefficient) or coefficient<=0:raise ValueError('Finite square Jacobian and positive time coefficient required')
    A=np.eye(len(J))-coefficient*J
    balanced,(scale,permutation)=matrix_balance(A,permute=False,separate=True)
    if not np.array_equal(permutation,np.arange(len(J))) or not np.all(np.isfinite(scale)) or min(scale)<=0 or max(scale)/min(scale)>1e16:raise ValueError('Bounded positive diagonal state scaling required')
    if not np.allclose(balanced,A*scale[None,:]/scale[:,None],rtol=1e-14,atol=1e-14):raise ValueError('Diagonal similarity contract')
    return scale


def physical_values(values,scale):
    x=np.asarray(values)
    if x.ndim==1:return scale*x
    if x.ndim==2:return scale[:,None]*x
    raise ValueError('Vector or column history required')
