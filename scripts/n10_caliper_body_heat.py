"""Finite independent caliper bodies, reusing the existing supported bank law.

This adapter is not yet selected by the common runtime. It replaces, rather
than duplicates, each chamber's ambient heat path and piston/contact heat
export. Disc-friction heat stays with its existing separate thermal owner;
disc-to-caliper conduction is not silently assumed. Capacities/conductances
are explicit hypotheses, not inferred product ratings.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Parameters:
    capacity_J_K: tuple
    ambient_conductance_W_K: tuple

    def __post_init__(self):
        if not isinstance(self.capacity_J_K, tuple) or not 1 <= len(self.capacity_J_K) <= 4:
            raise ValueError('One to four independent caliper bodies required')
        for name in ('capacity_J_K', 'ambient_conductance_W_K'):
            values = getattr(self, name)
            if not isinstance(values, tuple) or len(values) != len(self.capacity_J_K) or any(
                type(v) not in (float, int) or not np.isfinite(v) or
                (v <= 0 if name == 'capacity_J_K' else v < 0) for v in values):
                raise ValueError('Explicit finite capacities and nonnegative ambient conductances required')

    @property
    def count(self): return len(self.capacity_J_K)


def exchange(p, energy, gas_temperature, gas_conductance, piston_heat, ambient):
    """Body stores use ambient-relative joules; the last state is signed export."""
    arrays = [np.asarray(v, dtype=float) for v in (energy, gas_temperature, gas_conductance, piston_heat)]
    e, tg, conductance, dissipation = arrays
    if not isinstance(p, Parameters) or any(v.shape != (p.count,) or not np.all(np.isfinite(v)) for v in arrays):
        raise ValueError('Complete independent finite thermal channels required')
    if type(ambient) not in (float, int) or not np.isfinite(ambient) or ambient <= 0 or min(tg) <= 0 or min(conductance) < 0 or min(dissipation) < 0:
        raise ValueError('Positive Kelvin and passive heat paths required')
    tb = ambient + e/np.asarray(p.capacity_J_K)
    if min(tb) <= 0: raise ValueError('Positive absolute caliper-body temperatures required')
    to_gas = conductance*(tb-tg)
    to_ambient = np.asarray(p.ambient_conductance_W_K)*(tb-ambient)
    rate = np.r_[-to_gas+dissipation-to_ambient, sum(to_ambient)]
    return rate, to_gas, dict(caliper_body_temperature_K=tb, caliper_body_to_gas_W=to_gas,
        caliper_body_to_ambient_W=to_ambient, piston_dissipation_to_body_W=dissipation)


def evaluate(p, bp, state, controls, bus, gravity, regulator_fault='healthy', relief_fault='healthy'):
    from scripts import n10_caliper_bank as bank
    if bp.bodies is not None: raise ValueError('Do not add finite body heat twice')
    if not isinstance(p, Parameters) or p.count != bp.supply.count:
        raise ValueError('One finite body for every bank caliper required')
    y = np.asarray(state, dtype=float)
    if y.shape != (bp.size+p.count+1,) or not np.all(np.isfinite(y)):
        raise ValueError('Complete bank plus body stores and ambient export required')
    rate, meta = bank.evaluate(bp, y[:bp.size], controls, bus, gravity, regulator_fault, relief_fault)
    g = bp.supply.caliper
    temperature, dissipation = [], []
    for i in range(p.count):
        j = 5+8*i
        temperature.append(meta['calipers'][i]['chamber_temperature_K'])
        x, v = y[j+2:j+4]
        dissipation.append(g.piston_damping*v*v + bank.supply.gas.contacts(g, x, v)[2])
    body_rate, q, detail = exchange(p, y[bp.size:-1], temperature,
        [g.chamber_conductance]*p.count, dissipation, g.ambient_temperature)
    for i in range(p.count):
        j = 5+8*i
        old_q = g.chamber_conductance*(g.ambient_temperature-temperature[i])
        rate[j+1] += q[i]-old_q
        # The old heat ledger held ambient chamber exchange AND piston heat.
        # Historical accumulated export is retained, but neither rate is paid twice.
        rate[j+7] += old_q-dissipation[i]
    meta.update(detail)
    return np.r_[rate, body_rate], meta


def accounted(p, bp, state, gravity):
    from scripts import n10_caliper_bank as bank
    return bank.accounted(bp, state[:bp.size], gravity)+sum(state[bp.size:])
