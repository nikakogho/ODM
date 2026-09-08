"""Multi-turn fixed-route geometry on a rotating cylindrical capstan.

This is a kinematic/power reference, not a complete distributed contact model.
The route is held fixed relative to the carrier; lateral guide reactions are
needed to maintain it. It must not be confused with a rotating helical groove.
"""
from dataclasses import dataclass
import math
import numpy as np
from . import r13_wound_geometry as winding
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Geometry:
    radius: float = .03
    pitch: float = .0055
    turns: float = 6.
    diameter: float = .005
    def __post_init__(self):
        for name in ('radius','pitch','turns','diameter'): finite(getattr(self,name),name,positive=True)
        if self.radius<=self.diameter/2: raise EnergyError('capstan radius is a centerline radius and must exceed strand radius')
        # Reuse the independently tested minimum-distance helical clearance.
        winding.Helix(core_radius=self.radius-self.diameter/2,width=self.pitch*(self.turns+1)+self.diameter,
                      diameter=self.diameter,pitch=self.pitch,density=1.)
    @property
    def rise_per_radian(self): return self.pitch/(2*math.pi)
    @property
    def arc_per_radian(self): return math.hypot(self.radius,self.rise_per_radian)
    @property
    def length(self): return self.arc_per_radian*2*math.pi*self.turns
    @property
    def axial_span(self): return self.pitch*self.turns
    @property
    def curvature(self): return self.radius/self.arc_per_radian**2
    @property
    def torsion(self): return self.rise_per_radian/self.arc_per_radian**2


def frame(geometry,u):
    finite(u,'helical path fraction')
    if not 0<=u<=1: raise EnergyError('helical path fraction outside route')
    theta=2*math.pi*geometry.turns*u
    radial=np.array((math.cos(theta),math.sin(theta),0.))
    azimuth=np.array((-math.sin(theta),math.cos(theta),0.))
    point=geometry.radius*radial+np.array((0.,0.,geometry.rise_per_radian*theta))
    tangent=(geometry.radius*azimuth+np.array((0.,0.,geometry.rise_per_radian)))/geometry.arc_per_radian
    binormal=np.cross(tangent,radial)
    return {'point':point,'radial':radial,'azimuth':azimuth,'tangent':tangent,'binormal':binormal}


def slip(geometry,u,rope_speed,rotor_speed):
    finite(rope_speed,'material path speed'); finite(rotor_speed,'relative capstan speed')
    f=frame(geometry,u); incidence=np.column_stack((f['tangent'],-geometry.radius*f['azimuth']))
    relative=incidence@np.array((rope_speed,rotor_speed))
    return {**f,'incidence':incidence,'relative_velocity':relative,'speed':float(np.linalg.norm(relative)),
            'along_rope':float(relative@f['tangent']),'sideways':float(relative@f['binormal'])}


def kinetic_port(geometry,u,rope_speed,rotor_speed,normal_force,mu):
    """A resolved local normal force; no invented pressure or static certificate."""
    finite(normal_force,'normal contact force',nonnegative=True); finite(mu,'kinetic coefficient',nonnegative=True)
    row=slip(geometry,u,rope_speed,rotor_speed)
    if row['speed']==0 and normal_force*mu>0: raise EnergyError('zero slip needs a set-valued static contact solve')
    force=np.zeros(3) if row['speed']==0 else -mu*normal_force/row['speed']*row['relative_velocity']
    generalized=row['incidence'].T@force; heat=mu*normal_force*row['speed']
    return {**row,'force_on_rope':force,'generalized_force':generalized,'heat_power':heat,
            'power_residual':float(generalized@np.array((rope_speed,rotor_speed))+heat)}
