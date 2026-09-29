"""Held-guide Newton blocks with the exact live electrical/controller port.

Mass is constant only in the explicit held, fixed-attitude domain. Passive
environment-heat derivatives are omitted from Newton's matrix, never from the
RHS or the independent ledger. This is not a free-material derivative.
"""
import numpy as np
from scripts import n09_held_tangent as tangent,n09_rolling_guide as rolling,physical_increment_jacobian as jac


def evaluate(m,env,state,fixed,prepared,time,increment,origin,electrical_rates,relative_step=1e-6,before_contact=None):
    if type(env) is not rolling.Environment or not tangent.applicable(m,env,state,fixed):raise ValueError('Driven held-guide derivative scope')
    active,K,C=tangent.mechanical_blocks(m,env,state,fixed,prepared,before_contact=before_contact,guide_derivative='local')
    n=len(active)
    if len(origin)!=2*n+13:raise ValueError('Owned state dimensions required')
    J=np.zeros((2*n+13,2*n+13));J[:n,n:2*n]=np.eye(n)
    J[n:2*n,:n]=K;J[n:2*n,n:2*n]=C;J[n:2*n,2*n]=prepared.current_column
    rates=jac.evaluate(electrical_rates,time,increment,origin,relative_step)
    if rates.shape!=(10,2*n+13):raise ValueError('Exact ten electrical/ledger port rates required')
    J[2*n:2*n+10]=rates
    return J
