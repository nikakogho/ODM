"""Finite relief port reused by the owned bank, with no duplicate gas stores.

The response law is provisional. Ports transfer actual manifold mass/enthalpy
to explicit external ledgers. This does not qualify poppet inertia or recoil.
"""
from dataclasses import dataclass
import math
import numpy as np
from scripts import n10_pneumatic as gas


@dataclass(frozen=True)
class Parameters:
    crack_gauge_Pa:float=650000.
    full_open_band_Pa:float=30000.
    area_m2:float=1.6e-5
    time_constant_s:float=.005

    def __post_init__(self):
        if any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in vars(self).values()):
            raise ValueError('Positive finite relief parameters required')


def evaluate(p,g,state,manifold_mass,manifold_energy,fault='healthy'):
    y=np.asarray(state,dtype=float)
    if not isinstance(p,Parameters) or not isinstance(g,gas.Parameters) or y.shape!=(3,) or not np.all(np.isfinite(y)):
        raise ValueError('One owned relief opening/mass/enthalpy-export state required')
    if fault not in ('healthy','open','closed') or any(not math.isfinite(x) or x<=0 for x in (manifold_mass,manifold_energy)):
        raise ValueError('Physical manifold and explicit relief fault required')
    pressure=(g.gamma-1)*manifold_energy/g.reservoir_volume
    temperature=manifold_energy/(manifold_mass*g.cv)
    target=float(np.clip((pressure-g.ambient_pressure-p.crack_gauge_Pa)/p.full_open_band_Pa,0.,1.)) if fault=='healthy' else float(fault=='open')
    opening=float(np.clip(y[0],0.,1.))
    flow=gas.mass_flow(g,pressure,temperature,g.ambient_pressure,p.area_m2*opening)
    enthalpy=flow*g.cp*temperature
    return np.array([(target-y[0])/p.time_constant_s,flow,enthalpy]),dict(
        relief_opening=opening,relief_flow_kg_s=flow,relief_enthalpy_W=enthalpy,
        manifold_mass_rate_kg_s=-flow,manifold_energy_rate_W=-enthalpy)
