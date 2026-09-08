"""Resolve tension-only elastic integration intervals in a cubic Hermite span.

Material tangent is quadratic in the element parameter. Its squared length
minus one is quartic, so taut/slack boundaries can be located directly instead
of letting a fixed Gauss point switch an entire quadrature weight at once.
This utility supplies geometry integration intervals, not contact damping.
"""
import numpy as np
from .stage12a2_energy_ports import EnergyError


def intervals(tangent):
    samples=np.array([np.real(tangent(u)) for u in (0.,.5,1.)],dtype=float)
    if samples.shape!=(3,3) or not np.all(np.isfinite(samples)): raise EnergyError('invalid cubic-span tangents')
    c0=samples[0]; c2=2*(samples[2]-2*samples[1]+samples[0]); c1=samples[2]-samples[0]-c2
    coefficients=np.array((c0,c1,c2)); polynomial=np.zeros(5)
    for k in range(3): polynomial+=np.convolve(coefficients[:,k],coefficients[:,k])
    polynomial[0]-=1.
    scale=max(1.,float(np.max(abs(polynomial))))
    while len(polynomial)>1 and abs(polynomial[-1])<1e-14*scale: polynomial=polynomial[:-1]
    if len(polynomial)==1: return ((0.,1.),) if polynomial[0]>0 else ()
    roots=np.polynomial.polynomial.polyroots(polynomial)
    points=[0.,1.]
    for root in roots:
        if abs(root.imag)<1e-8 and 0<root.real<1: points.append(float(root.real))
    points=sorted(set(points)); result=[]
    for a,b in zip(points,points[1:]):
        if b-a<1e-14: continue
        if np.polynomial.polynomial.polyval((a+b)/2,polynomial)>0: result.append((a,b))
    return tuple(result)


def elastic_integral(tangent,ea,reference_length,nodes,weights):
    """Complex-step-compatible first derivatives despite real root locations.

    Moving-boundary terms vanish because energy density is zero at stretch=1.
    This statement applies to the first derivative, not arbitrary nested AD.
    """
    result=0.
    for a,b in intervals(tangent):
        for u,w in zip(nodes,weights):
            t=tangent(a+(b-a)*u); strain=np.sqrt(t@t)-1.
            result+=.5*ea*reference_length*(b-a)*w*strain*strain
    return result
