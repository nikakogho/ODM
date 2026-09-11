"""Exact moving-material-cut inventories, not a spool/outlet constitutive law.

The left cut bounds free material [a,b]. Material enters at -rho*a_dot.
All returned rates are INTO that free domain. A storage join must receive
their opposites; the boundary-work term alone does not close the energy port.
"""
import numpy as np
from scripts.spatial_material_flux import Material


def left_port(material:Material,gradient,velocity,cut_speed,position):
    g=np.asarray(gradient,dtype=float);v=np.asarray(velocity,dtype=float);x=np.asarray(position,dtype=float)
    stress,potential,_=material.law(g)
    if v.shape!=(3,) or x.shape!=(3,) or not np.all(np.isfinite(np.r_[v,x,cut_speed])):raise ValueError('Finite port position, material velocity and cut speed')
    mass=-material.density*cut_speed;outlet_velocity=v+cut_speed*g
    force=-stress;momentum=force+mass*v
    energy=float(force@v+mass*(.5*(v@v)+potential/material.density))
    boundary_work=float(force@outlet_velocity)
    return dict(mass_rate=float(mass),momentum_rate=momentum,angular_momentum_rate=np.cross(x,momentum),energy_rate=energy,outlet_velocity=outlet_velocity,traction_force=force,boundary_work=boundary_work,transport_energy_rate=energy-boundary_work)
