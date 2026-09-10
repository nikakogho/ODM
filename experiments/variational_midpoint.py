"""Implicit midpoint experiment; residual and convergence are explicit gates."""
import numpy as np
from scipy.optimize import root
from . import variational_winding as w


def step(m,q,v,dt,force=None):
    w.validate(m,q,v)
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive timestep')
    q=np.asarray(q);v=np.asarray(v)
    def residual(change):
        midq=q+dt*v/2+dt*change/4;midv=v+change/2
        return change-dt*w.evaluate(m,midq,midv,force)['acceleration']
    solution=root(residual,np.zeros(m.size),method='hybr',options=dict(xtol=1e-10,maxfev=300))
    error=float(np.max(np.abs(residual(solution.x))))
    if not solution.success or error>2e-9:raise RuntimeError(f'Implicit solve rejected: {solution.message}; residual={error}')
    newv=v+solution.x;newq=q+dt*(v+newv)/2;w.validate(m,newq,newv)
    return newq,newv,dict(residual=error,evaluations=solution.nfev)
