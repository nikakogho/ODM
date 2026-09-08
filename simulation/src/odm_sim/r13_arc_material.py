"""Smooth monotone material map on a fixed circular guide arc.

Bernstein material controls allow continuous nonuniform strain around the
arc. This is a representation/kinematics primitive, not a friction solver.
Degree one recovers the earlier uniform-strain arc exactly.
"""
import math
from functools import lru_cache
import numpy as np
from .stage12a2_energy_ports import finite, EnergyError


def basis(degree,u):
    if type(degree) is not int or not 1<=degree<=32: raise EnergyError('arc material degree outside 1..32')
    return _basis(degree,u).copy()


@lru_cache(maxsize=1024,typed=True)
def _basis(degree,u):
    result=np.array([math.comb(degree,k)*u**k*(1-u)**(degree-k) for k in range(degree+1)])
    result.flags.writeable=False
    return result


def derivative_basis(degree,u):
    return _derivative_basis(degree,u).copy()


@lru_cache(maxsize=1024,typed=True)
def _derivative_basis(degree,u):
    lower=np.array([math.comb(degree-1,k)*u**k*(1-u)**(degree-1-k) for k in range(degree)])
    result=np.zeros(degree+1,dtype=lower.dtype)
    result[1:]+=lower; result[:-1]-=lower
    result=degree*result
    result.flags.writeable=False
    return result


@lru_cache(maxsize=33)
def _powers(degree):
    # Cache factors separately: reassociating their product changes roundoff.
    return tuple((np.polynomial.Polynomial((0.,1.))**k,
                  np.polynomial.Polynomial((1.,-1.))**(degree-k)) for k in range(degree+1))


def clear_numerical_caches():
    """Discard only pure basis data; no mechanical or solver state is cached."""
    _basis.cache_clear(); _derivative_basis.cache_clear(); _powers.cache_clear()


def validate(controls):
    if not 2<=len(controls)<=33: raise EnergyError('arc needs 2..33 material controls')
    for x in controls: finite(x,'arc material control')
    if any(b<=a for a,b in zip(controls,controls[1:])): raise EnergyError('arc material map must be strictly monotone')


def evaluate(controls,u,arc_length,ea):
    validate(controls); finite(u,'arc parameter'); finite(arc_length,'arc length',positive=True); finite(ea,'EA',positive=True)
    if not 0<=u<=1: raise EnergyError('arc parameter outside span')
    return raw_evaluate(np.asarray(controls),u,arc_length,ea)


def raw_evaluate(controls,u,arc_length,ea):
    degree=len(controls)-1; b=basis(degree,u); db=derivative_basis(degree,u)
    measure=db@controls; stretch=arc_length/measure; strain=stretch-1
    tension=ea*strain if np.real(strain)>0 else 0.
    energy=.5*ea*strain*strain*measure if np.real(strain)>0 else 0.
    return {'label':b@controls,'measure':measure,'stretch':stretch,'tension':tension,'elastic_density_du':energy,
            'label_gradient':b,'measure_gradient':db,'stretch_gradient':-stretch/measure*db,
            'material_parameter_velocity_gradient':-b/measure}


def fit_steady_tension(degree,arc_length,ea,tail_tension,mu,wrap):
    """Benchmark representation of T(u)=T_tail exp(mu*wrap*u), not a fit to data.

    Integrate ds/du=arc_length/(1+T/EA), then fit its smooth material map.
    End material labels are fixed exactly; monotonicity is verified afterward.
    """
    for value in (arc_length,ea,tail_tension,mu,wrap): finite(value,'steady arc benchmark',positive=True)
    u=np.linspace(0,1,max(65,4*degree+1)); nodes,weights=np.polynomial.legendre.leggauss(48)
    def label(x):
        z=x*(nodes+1)/2
        return float(x/2*np.sum(weights*arc_length/(1+tail_tension*np.exp(mu*wrap*z)/ea)))
    values=np.array([label(x) for x in u]); design=np.array([basis(degree,x) for x in u])
    controls=np.zeros(degree+1); controls[-1]=values[-1]
    if degree>1: controls[1:-1]=np.linalg.lstsq(design[:,1:-1],values-design[:,-1]*controls[-1],rcond=None)[0]
    result=tuple(map(float,controls)); validate(result); return result


def elastic_integral(controls,arc_length,ea,nodes,weights):
    """Integrate taut portions of a nonuniform arc, including moving boundaries."""
    degree=len(controls)-1
    poly=np.polynomial.Polynomial((0.,))
    for k,value in enumerate(np.real(controls)):
        left,right=_powers(degree)[k]
        poly+=value*math.comb(degree,k)*left*right
    threshold=poly.deriv()-arc_length; coefficients=threshold.coef
    scale=max(1.,float(np.max(abs(coefficients))))
    while len(coefficients)>1 and abs(coefficients[-1])<1e-14*scale: coefficients=coefficients[:-1]
    roots=np.polynomial.polynomial.polyroots(coefficients) if len(coefficients)>1 else ()
    points=sorted(set((0.,1.,*(float(z.real) for z in roots if abs(z.imag)<1e-8 and 0<z.real<1))))
    result=0.
    for a,b in zip(points,points[1:]):
        if np.polynomial.polynomial.polyval((a+b)/2,coefficients)>=0: continue
        for u,w in zip(nodes,weights):
            row=raw_evaluate(controls,a+(b-a)*u,arc_length,ea)
            result+=(b-a)*w*row['elastic_density_du']
    return result
