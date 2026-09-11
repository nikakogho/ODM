"""Editable equivalent-annulus winding inventory; not level-wind/contact physics."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class Winding:
    line_diameter:float=.005
    drum_width:float=.08
    packing:float=.8
    flange_radius:float=.1

    def __post_init__(self):
        if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in vars(self).values()) or self.packing>1:raise ValueError('Positive SI winding dimensions and packing <=1')


def inventory(winding,core_radius,total_length,paid_length,density,dry_inertia):
    if not isinstance(winding,Winding) or any(type(v) not in (int,float) or not math.isfinite(v) for v in (core_radius,total_length,paid_length,density,dry_inertia)) or min(core_radius,total_length,density,dry_inertia)<=0 or not 0<=paid_length<=total_length or winding.flange_radius<=core_radius:raise ValueError('Complete bounded winding inventory')
    alpha=winding.line_diameter**2/(4*winding.drum_width*winding.packing);capacity=(winding.flange_radius**2-core_radius**2)/alpha
    if total_length>capacity:raise ValueError('Full line inventory does not fit selected drum envelope')
    stored=total_length-paid_length;radius=math.sqrt(core_radius**2+alpha*stored);rope_inertia=density*(core_radius**2*stored+.5*alpha*stored**2);inertia=dry_inertia+rope_inertia;radius_derivative=-alpha/(2*radius);effective=inertia/radius**2
    return dict(radius=radius,radius_derivative=radius_derivative,inertia=inertia,rope_inertia=rope_inertia,stored_mass=density*stored,effective_mass=effective,effective_mass_derivative=-density-2*effective*radius_derivative/radius,capacity=capacity)
