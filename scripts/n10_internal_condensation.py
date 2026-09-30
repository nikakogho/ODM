"""Exact elimination of owned internal actuator coordinates.

Keeps the existing cable/body coordinate layout. Acceleration constraints and
instantaneous mode impulses must use this same condensed mass, with recovered
piston acceleration/velocity; projecting only the outer coordinates is wrong.
This algebraic port does not authorize gas-flow or hardware qualifications.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Condensed:
    mass: np.ndarray
    load: np.ndarray
    internal_response: np.ndarray
    internal_free: np.ndarray

    def recover_acceleration(self, outer):
        return self.internal_free-self.internal_response@np.asarray(outer)

    def recover_velocity_jump(self, outer_jump):
        return -self.internal_response@np.asarray(outer_jump)


def condense(mass, load, outer_size):
    M=np.asarray(mass,dtype=float);F=np.asarray(load,dtype=float)
    if (M.ndim!=2 or M.shape[0]!=M.shape[1] or F.shape!=(len(M),)
            or type(outer_size) is not int or not 1<=outer_size<len(M)
            or not np.all(np.isfinite(M)) or not np.all(np.isfinite(F))
            or not np.allclose(M,M.T,rtol=0.,atol=1e-12)):
        raise ValueError('Finite symmetric full mass and matching load required')
    try:np.linalg.cholesky(M)
    except np.linalg.LinAlgError as e:raise ValueError('Positive definite owned mass required') from e
    n=outer_size;internal=M[n:,n:];response=np.linalg.solve(internal,M[n:,:n]);free=np.linalg.solve(internal,F[n:])
    return Condensed(M[:n,:n]-M[:n,n:]@response,F[:n]-M[:n,n:]@free,response,free)


def project(mass, velocity, outer_size, constraint, target=None):
    """Minimum-kinetic-change outer constraints, retaining internal momentum.

    A @ outer_velocity_after = target. The constraint impulse acts only on
    outer coordinates. Return full velocity, signed kinetic change, impulse.
    Nonzero target can add work; never relabel all projection work as heat.
    """
    M=np.asarray(mass,dtype=float);v=np.asarray(velocity,dtype=float)
    c=condense(M,np.zeros(len(M)),outer_size);A=np.asarray(constraint,dtype=float)
    if (v.shape!=(len(M),) or not np.all(np.isfinite(v)) or A.ndim!=2
            or A.shape[1]!=outer_size or not 1<=len(A)<=outer_size
            or not np.all(np.isfinite(A))):raise ValueError('Finite complete velocity and outer constraints required')
    b=np.zeros(len(A)) if target is None else np.asarray(target,dtype=float)
    if b.shape!=(len(A),) or not np.all(np.isfinite(b)):raise ValueError('Matching finite constraint targets required')
    response=np.linalg.solve(c.mass,A.T);mobility=A@response
    if np.linalg.matrix_rank(mobility)!=len(A):raise ValueError('Independent impulse constraints required')
    impulse=np.linalg.solve(mobility,b-A@v[:outer_size]);jump=response@impulse
    full_jump=np.r_[jump,c.recover_velocity_jump(jump)];after=v+full_jump
    return after,float(v@M@full_jump+.5*full_jump@M@full_jump),impulse
