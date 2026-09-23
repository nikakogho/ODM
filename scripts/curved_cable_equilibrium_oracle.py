"""Independent taut, elastic cable equilibrium in material coordinates.

Prescribed lower-end traction, not a solve for prescribed endpoint positions.
No reel, body, contact, slack or hardware qualification.
"""
import numpy as np
from numpy.polynomial.legendre import leggauss


def sample(ea, density, length, cells, traction, gravity, order=16):
    for value in (ea, density, length):
        if type(value) not in (int, float) or not np.isfinite(value) or value <= 0:
            raise ValueError('Positive finite EA, material density and length required')
    if type(cells) is not int or not 2 <= cells <= 512:
        raise ValueError('Bounded integer cell count required')
    if type(order) is not int or not 2 <= order <= 64:
        raise ValueError('Bounded integer quadrature order required')
    p0, gravity = np.asarray(traction, dtype=float), np.asarray(gravity, dtype=float)
    if p0.shape != (3,) or gravity.shape != (3,) or not np.all(np.isfinite([p0, gravity])):
        raise ValueError('Finite spatial traction and gravity required')
    slope = -density * gravity
    closest = 0. if slope @ slope == 0 else np.clip(-(p0 @ slope)/(slope @ slope), 0., length)
    minimum = float(np.linalg.norm(p0 + closest*slope))
    if minimum <= 1e-8:
        raise ValueError('Strictly positive tension along the entire cable required')
    faces = np.linspace(0., length, cells+1)
    nodes, weights = leggauss(order)
    s = (faces[:-1, None]+faces[1:, None])/2 + length/(2*cells)*nodes
    p = p0 + s[..., None]*slope
    norm = np.linalg.norm(p, axis=-1)
    gradient = p/norm[..., None] + p/ea
    averages = np.einsum('q,nqj->nj', weights/2, gradient)
    points = np.vstack((np.zeros(3), length/cells*np.cumsum(averages, axis=0)))
    return dict(gradients=averages, positions=points,
                face_tractions=p0+faces[:, None]*slope,
                minimum_tension_N=minimum)
