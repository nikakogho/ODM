"""Opt-in local hydrostatic reconstruction, not a dynamics/true-slack model.

Recover a center traction whose gravity-varying taut elastic gradient has
the supplied cell average. No normalization or mutation of that average.
"""
import numpy as np
from functools import lru_cache
from numpy.polynomial.legendre import leggauss
from scipy.optimize import least_squares


@lru_cache(maxsize=2)
def _quadrature(order):
    nodes,weights=leggauss(order)
    nodes.flags.writeable=False;weights.flags.writeable=False
    return nodes,weights


def _average(p, slope, width, ea, order):
    nodes, weights=_quadrature(order)
    stress=p+width/2*nodes[:,None]*slope
    norm=np.linalg.norm(stress,axis=1)
    if min(norm)<=1e-14:raise ValueError('Singular quadrature traction')
    direction=stress/norm[:,None]
    mean=(weights/2)@(direction+stress/ea)
    compliance=np.einsum('q,qij->ij',weights/2,
        (np.eye(3)-direction[:,:,None]*direction[:,None,:])/norm[:,None,None]+np.eye(3)/ea)
    return mean,compliance


def reconstruct(gradient, ea, density, width, gravity, max_evaluations=100):
    for value in (ea,density,width):
        if type(value) not in (int,float) or not np.isfinite(value) or value<=0:
            raise ValueError('Positive finite material constants and cell width required')
    if type(max_evaluations) is not int or not 1<=max_evaluations<=200:
        raise ValueError('Bounded integer solve budget required')
    g,b=np.asarray(gradient,dtype=float),np.asarray(gravity,dtype=float)
    if g.shape!=(3,) or b.shape!=(3,) or not np.all(np.isfinite([g,b])):
        raise ValueError('Finite spatial gradient and gravity required')
    norm=float(np.linalg.norm(g));slope=-density*b
    if norm<=1e-12:raise ValueError('Collapsed average has no qualified taut reconstruction')
    scale=max(ea*max(norm-1,0),np.linalg.norm(slope)*width,1e-3)
    guess=scale*g/norm
    if np.linalg.norm(slope)==0 and norm<=1:
        raise ValueError('No positive taut zero-gravity reconstruction')
    fit=least_squares(lambda p:_average(p,slope,width,ea,32)[0]-g,guess,
        jac=lambda p:_average(p,slope,width,ea,32)[1],x_scale=scale,
        ftol=1e-13,xtol=1e-13,gtol=1e-15,max_nfev=max_evaluations)
    p=fit.x
    s=0. if slope@slope==0 else float(np.clip(-(p@slope)/(slope@slope),-width/2,width/2))
    minimum=float(np.linalg.norm(p+s*slope))
    mean,jac=_average(p,slope,width,ea,32)
    finer,_=_average(p,slope,width,ea,64)
    error=float(np.linalg.norm(mean-g));quadrature=float(np.linalg.norm(finer-mean))
    if not fit.success or error>1e-10 or quadrature>1e-10 or minimum<=1e-8:
        raise ValueError(f'Unqualified taut reconstruction: residual={error}, quadrature={quadrature}, minimum_tension={minimum}, success={fit.success}')
    return dict(center_traction=p,face_tractions=np.vstack((p-width/2*slope,p+width/2*slope)),
        reconstructed_average=mean,average_error=error,quadrature_error=quadrature,
        minimum_tension_N=minimum,inverse_compliance=np.linalg.inv(jac),evaluations=int(fit.nfev))
