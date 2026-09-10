"""Exact two-port Schur reduction for fixed-normal clutch/brake selection."""
import numpy as np
from simulation.src.odm_sim import r13_coulomb_modes as modes


def system(matrix,incidence,velocity,acceleration,target):
    response=np.linalg.solve(matrix,incidence)
    return incidence.T@response,incidence.T@velocity,incidence.T@acceleration-target


def choose(matrix,incidence,velocity,acceleration,target,caps,known_zero=(),exclude=()):
    mobility,relative,free=system(matrix,incidence,velocity,acceleration,target)
    # Preserve the original generalized-coordinate roundoff scale. Recomputing
    # it from already-cancelled relative velocities would create false slip.
    tolerance=64*np.finfo(float).eps*np.sum(abs(incidence),axis=0)*max(float(np.max(abs(velocity))),1e-30)
    relative=np.where(abs(relative)<=tolerance,0.,relative);count=incidence.shape[1]
    return modes.choose(mobility,relative,free,np.eye(count),np.ones(count),np.zeros((count,count)),caps,caps,np.zeros(count),known_zero=known_zero,exclude=exclude)
