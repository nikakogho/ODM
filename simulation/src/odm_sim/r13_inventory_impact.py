"""Ideal finite-inventory impact in an already assembled inertia metric.

This is an instantaneous impulse reference. It does not localize boundary time,
hold the subsequent boundary, predict peak force or assign lost energy to heat.
"""
from dataclasses import dataclass
import numpy as np
from .stage12a2_energy_ports import EnergyError, finite


@dataclass(frozen=True)
class Boundary:
    coordinate: int
    side: str
    restitution: float = 0.
    def __post_init__(self):
        if type(self.coordinate) is not int or self.coordinate<0 or self.side not in ('empty','full'): raise EnergyError('invalid inventory boundary')
        finite(self.restitution,'inventory restitution',nonnegative=True)
        if self.restitution>1: raise EnergyError('inventory impact cannot add energy')


def impact(matrix,constraint,velocity,boundary):
    matrix=np.asarray(matrix,dtype=float); c=np.asarray(constraint,dtype=float); v=np.asarray(velocity,dtype=float)
    n=len(v); index=boundary.coordinate
    if matrix.shape!=(n,n) or c.ndim!=2 or c.shape[1]!=n or index>=n or any(not np.all(np.isfinite(x)) for x in (matrix,c,v)):
        raise EnergyError('inventory impact dimensions/data disagree')
    if np.max(abs(matrix-matrix.T))>1e-10 or np.linalg.eigvalsh(matrix)[0]<=0: raise EnergyError('inventory impact needs positive symmetric inertia')
    inverse=np.linalg.inv(matrix)
    if len(c):
        ic=inverse@c.T; gram=c@ic
        if np.linalg.matrix_rank(gram,tol=max(1e-30,float(np.max(abs(gram))))*1e-12)<len(c): raise EnergyError('dependent impact constraints')
        mobility=inverse-ic@np.linalg.solve(gram,c@inverse)
    else: mobility=inverse
    outward=(-1. if boundary.side=='empty' else 1.)*v[index]
    if outward<=0:
        return {'velocity':v.copy(),'impulse':0.,'constraint_impulse':np.zeros(len(c)),
                'unresolved_impact_loss':0.,'active':False,'force_balance_residual':0.}
    inverse_effective=mobility[index,index]
    if inverse_effective<=1e-14: raise EnergyError('inventory direction already constrained or numerically unresolved')
    impulse=-(1+boundary.restitution)*v[index]/inverse_effective
    after=v+mobility[:,index]*impulse
    generalized=np.eye(n)[:,index]*impulse
    reaction=-np.linalg.solve(gram,c@inverse@generalized) if len(c) else np.zeros(0)
    loss=.5*(1-boundary.restitution**2)*v[index]**2/inverse_effective
    # A pre-existing bilateral velocity defect can do impulse work. Expose it,
    # rather than confusing it with dissipated impact energy.
    constraint_work=float(.5*(c@(v+after))@reaction)
    discrepancy=float(.5*after@matrix@after-.5*v@matrix@v+loss-constraint_work)
    return {'velocity':after,'impulse':float(impulse),'constraint_impulse':reaction,'unresolved_impact_loss':float(loss),
            'constraint_work':constraint_work,'energy_discrepancy':discrepancy,'active':True,
            'force_balance_residual':float(np.linalg.norm(matrix@(after-v)-generalized-c.T@reaction))}
