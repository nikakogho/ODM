"""Exact constraint-space solve over the existing consistent-mass operator.

No physical approximation. Intended for a few fixed body/port coordinates,
not thousands of contact constraints or a change in cable discretization.
"""
import numpy as np
from scripts.arrow_mass_solve import kernel


def project(matrix,free,constraints,bias,cells):
    response=kernel(matrix,np.ascontiguousarray(constraints.T),cells)
    loads=np.linalg.solve(constraints@response,constraints@(bias-free))
    acceleration=free+response@loads
    return acceleration,loads
