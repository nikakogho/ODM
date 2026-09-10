"""Exact two-port Schur reduction for fixed-normal clutch/brake selection."""
import numpy as np
from simulation.src.odm_sim import r13_coulomb_modes as modes


def system(matrix,incidence,velocity,acceleration,target):
    response=np.linalg.solve(matrix,incidence)
    return incidence.T@response,incidence.T@velocity,incidence.T@acceleration-target


def choose(matrix,incidence,velocity,acceleration,target,caps,known_zero=(),exclude=()):
    mobility,relative,free=system(matrix,incidence,velocity,acceleration,target)
    return modes.choose(mobility,relative,free,np.eye(2),np.ones(2),np.zeros((2,2)),caps,caps,np.zeros(2),known_zero=known_zero,exclude=exclude)
