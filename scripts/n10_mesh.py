"""Owned optional backlash using the existing R07 passive contact law.

The legacy bilateral Kelvin-Voigt law remains the default. Explicit backlash
selects non-adhesive tooth contact: unloading damping cannot pull a flank.
Its zero-gap, zero-damping limit equals the legacy elastic law, not arbitrary
bilateral damping while a flank is separating. Input is total output-side gap.
"""
from dataclasses import dataclass
from types import SimpleNamespace
import math
from simulation.src.odm_sim.r07_motor_gear import mesh as contact_mesh


@dataclass(frozen=True)
class Parameters:
    backlash_rad: float = .002

    def __post_init__(self):
        if type(self.backlash_rad) not in (float,int) or not math.isfinite(self.backlash_rad) or self.backlash_rad<0:raise ValueError('Finite nonnegative output-side total backlash required')


def evaluate(parameters,gear,delta,rate):
    if parameters is None:
        return dict(torque=gear.mesh_stiffness*delta+gear.mesh_damping*rate,
                    energy=.5*gear.mesh_stiffness*delta**2,loss=gear.mesh_damping*rate**2)
    if not isinstance(parameters,Parameters):raise ValueError('Explicit mesh parameters required')
    return contact_mesh(SimpleNamespace(backlash=parameters.backlash_rad,stiffness=gear.mesh_stiffness,damping=gear.mesh_damping),float(delta),float(rate))
