"""Two finite vessel walls. Provisional lumped heat paths, not a CFD model.

Gas energy remains owned by the bank; this module owns only wall energies
relative to ambient and signed ambient export. Heat-transfer coefficients
must be bounded or measured; catalogue vessel mass does not identify them.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Parameters:
    capacity_J_K:tuple=(1790.5,271.5)
    gas_conductance_W_K:tuple=(0.,0.)
    ambient_conductance_W_K:tuple=(0.,0.)

    def __post_init__(self):
        for name in ('capacity_J_K','gas_conductance_W_K','ambient_conductance_W_K'):
            v=getattr(self,name)
            if not isinstance(v,tuple) or len(v)!=2 or any(type(x) not in (int,float) for x in v) or not np.all(np.isfinite(v)) or min(v)<0 or (name=='capacity_J_K' and min(v)<=0):raise ValueError('Two finite capacities and nonnegative conductances required')


def evaluate(p,state,gas_temperature,ambient_temperature):
    z=np.asarray(state,dtype=float);tg=np.asarray(gas_temperature,dtype=float)
    if not isinstance(p,Parameters) or z.shape!=(3,) or tg.shape!=(2,) or not np.all(np.isfinite(z)) or not np.all(np.isfinite(tg)) or np.min(tg)<=0 or not np.isfinite(ambient_temperature) or ambient_temperature<=0:raise ValueError('Finite owned wall state and positive absolute temperatures required')
    tw=ambient_temperature+z[:2]/p.capacity_J_K
    if min(tw)<=0:raise ValueError('Positive absolute wall temperature required')
    to_gas=np.asarray(p.gas_conductance_W_K)*(tw-tg)
    to_ambient=np.asarray(p.ambient_conductance_W_K)*(tw-ambient_temperature)
    rate=np.r_[-to_gas-to_ambient,sum(to_ambient)]
    return rate,to_gas,dict(wall_temperature_K=tw,gas_wall_heat_W=to_gas,wall_ambient_heat_W=to_ambient)
