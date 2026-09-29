"""Provisional passive cable dissipation ports for independent investigation.

No coefficient is measured. Zero-air/zero-viscosity remain exact baselines.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from experiments import variational_winding as w


@dataclass(frozen=True)
class Parameters:
    air_density: float = 1.225
    transverse_cd: float = 1.2
    axial_cd: float = .01
    hook_cd_area: float = .001
    strain_viscosity: float = 0.

    def __post_init__(self):
        for value in vars(self).values():
            if type(value) not in (int,float) or not np.isfinite(value) or value<0:raise ValueError('Nonnegative finite dissipation input')


@lru_cache(maxsize=4)
def quadrature_rule(order):return np.polynomial.legendre.leggauss(order)


def evaluate_reference(m,q,v,p,quadrature=4):
    if quadrature not in (2,4,8,16):raise ValueError('Explicit quadrature order required')
    if p.air_density==0 and p.strain_viscosity==0:return np.zeros(m.size),0.,0.
    q=np.asarray(q);v=np.asarray(v);_,_,_,points,maps=w.kinematics(m,q);force=np.zeros(m.size);air_heat=0.;strain_heat=0.
    nodes,weights=quadrature_rule(quadrature) if p.air_density else ((),())
    for i in range(m.cells):
        h,hp,b=w.reference_element(m,q[6],i)
        edge=points[i+1]-points[i];length=np.linalg.norm(edge)
        if length<1e-14:continue
        tangent=edge/length;gradient=edge/h
        for node,weight in zip(nodes,weights):
            z=(node+1)/2;mapping=(1-z)*maps[i]+z*maps[i+1];mapping[:,6]+=(1-b-z*hp)*gradient
            velocity=mapping@v;axial=np.dot(velocity,tangent)*tangent;normal=velocity-axial
            physical=-.25*weight*p.air_density*m.diameter*length*(p.transverse_cd*np.linalg.norm(normal)*normal+p.axial_cd*np.linalg.norm(axial)*axial)
            force+=mapping.T@physical;air_heat-=float(physical@velocity)
        # Rate of the resolved element stretch, including changing material h.
        # Tension-only Kelvin-Voigt branch: no artificial compressive cable force.
        stretch=length/h
        if stretch>1 and p.strain_viscosity:
            rate_map=tangent@(maps[i+1]-maps[i])/h;rate_map[6]-=stretch*hp/h
            rate=float(rate_map@v);elastic=m.ea*(stretch-1)
            viscous=max(-elastic,p.strain_viscosity*rate)
            force-=h*viscous*rate_map;strain_heat+=h*viscous*rate
    velocity=maps[-1]@v;physical=-.5*p.air_density*p.hook_cd_area*np.linalg.norm(velocity)*velocity
    force+=maps[-1].T@physical;air_heat-=float(physical@velocity)
    return force,air_heat,strain_heat


def evaluate(m,q,v,p,quadrature=4):
    if quadrature not in (2,4,8,16):raise ValueError('Explicit quadrature order required')
    force=np.zeros(m.size);air_heat=0.;strain_heat=0.
    if p.air_density:
        from scripts.n09_air_kernel import evaluate as air
        force,air_heat=air(m,q,v,p,quadrature)
    if p.strain_viscosity>0:
        from scripts.n09_viscosity_kernel import evaluate as fast
        extra,strain_heat=fast(m,q,v,p.strain_viscosity);force+=extra
    return force,float(air_heat),float(strain_heat)
