"""Conditional pressure-operated relief port on the supported air reference.

First-order opening is a sensitivity law, not a selected/calibrated valve.
Mass and enthalpy export are owned; poppet inertia and free-body recoil are
not resolved here. No pressure clamp or removal of a failed trajectory.
"""
from dataclasses import dataclass,field
import math
import numpy as np
from scripts import n10_regulated_supply as supply


@dataclass(frozen=True)
class Parameters:
    supply:supply.Parameters=field(default_factory=supply.Parameters)
    crack_gauge_Pa:float=650000.
    full_open_band_Pa:float=30000.
    area_m2:float=1.6e-5
    time_constant_s:float=.005

    def __post_init__(self):
        if not isinstance(self.supply,supply.Parameters):raise ValueError('One owned regulated supply required')
        for k,v in vars(self).items():
            if k=='supply':continue
            if type(v) not in (int,float) or not math.isfinite(v) or v<=0:raise ValueError('Positive finite relief sensitivity parameters required')


def initial(p):return np.r_[supply.initial(p.supply),0.,0.,0.]


def evaluate(p,y,controls,regulator_fault='healthy',relief_fault='healthy'):
    y=np.asarray(y,dtype=float);n=6+8*p.supply.count
    if y.shape!=(n+3,) or not np.all(np.isfinite(y)) or relief_fault not in ('healthy','closed','open'):raise ValueError('Complete owned relief state/fault required')
    rates,meta=supply.evaluate(p.supply,y[:n],controls,regulator_fault);g=p.supply.caliper
    pressure=meta['manifold_pressure_Pa'];temperature=y[3]/(y[2]*g.cv)
    target=float(np.clip((pressure-g.ambient_pressure-p.crack_gauge_Pa)/p.full_open_band_Pa,0.,1.)) if relief_fault=='healthy' else float(relief_fault=='open')
    opening=float(np.clip(y[n],0.,1.));flow=supply.gas.mass_flow(g,pressure,temperature,g.ambient_pressure,p.area_m2*opening);enthalpy=flow*g.cp*temperature
    rates[2]-=flow;rates[3]-=enthalpy
    return np.r_[rates,(target-y[n])/p.time_constant_s,flow,enthalpy],dict(**meta,relief_opening=opening,relief_flow_kg_s=flow,relief_export_kg=y[-2])


def accounted(p,y):return supply.accounted(p.supply,y[:-3])+y[-1]
def mass_accounted(p,y):return supply.mass_accounted(p.supply,y[:-3])+y[-2]
