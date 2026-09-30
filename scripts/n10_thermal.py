"""Provisional lumped thermal owners; partition, not duplicate generated heat.

Stores are excess energy relative to fixed ambient; cooling export is signed.
The example capacities/conductances are assumed, not product ratings or fits.
Environment/cable/guide heat is not silently assigned to a drivetrain owner.
"""
from dataclasses import dataclass
import numpy as np

NAMES=('motor','esc','battery','dump','snubber','gearbox','clutch','brake','traverse')


@dataclass(frozen=True)
class Parameters:
    capacity_J_K: tuple = (700.,50.,3000.,150.,100.,400.,150.,500.,100.)
    conductance_W_K: tuple = (6.,2.,3.,4.,1.,3.,1.,5.,1.)
    ambient_K: float = 298.15
    # Provisional sensitivity/controller envelopes, NOT catalogue ratings.
    derate_K: tuple = (353.15,353.15,323.15,473.15,473.15,373.15,423.15,423.15,373.15)
    shutdown_K: tuple = (373.15,373.15,353.15,573.15,573.15,423.15,573.15,573.15,423.15)

    def __post_init__(self):
        for name,positive in (('capacity_J_K',True),('conductance_W_K',False)):
            values=getattr(self,name)
            if not isinstance(values,tuple) or len(values)!=len(NAMES) or any(type(v) not in (int,float) or not np.isfinite(v) or (v<=0 if positive else v<0) for v in values):raise ValueError('Nine finite physical thermal owners required')
        if type(self.ambient_K) not in (int,float) or not np.isfinite(self.ambient_K) or self.ambient_K<=0:raise ValueError('Positive ambient Kelvin required')
        for values in (self.derate_K,self.shutdown_K):
            if not isinstance(values,tuple) or len(values)!=len(NAMES) or any(type(v) not in (int,float) or not np.isfinite(v) or v<=0 for v in values):raise ValueError('Nine finite positive temperature thresholds required')
        if any(a>=b for a,b in zip(self.derate_K,self.shutdown_K)):raise ValueError('Thermal fade interval must be ordered')


def allocate(generated):
    """Seven circuit + clutch/brake/environment + optional gear/traverse."""
    values=np.asarray(generated,dtype=float)
    if values.shape not in ((10,),(12,)) or not np.all(np.isfinite(values)) or np.any(values<0):raise ValueError('Exact nonnegative generated-heat layout required')
    extra=values[10:] if len(values)==12 else (0.,0.)
    return np.array((*values[:5],values[5]+values[6]+extra[0],values[7],values[8],extra[1]))


def temperatures(p,stored):
    stored=np.asarray(stored,dtype=float)
    if stored.shape!=(len(NAMES),) or not np.all(np.isfinite(stored)):raise ValueError('Finite thermal stores required')
    result=p.ambient_K+stored/np.asarray(p.capacity_J_K)
    if np.any(result<=0):raise ValueError('Temperature below absolute zero')
    return result


def rates(p,stored,generated):
    temp=temperatures(p,stored)
    cooling=np.asarray(p.conductance_W_K)*(temp-p.ambient_K)
    return allocate(generated)-cooling,cooling


def scales(p,stored):
    temp=temperatures(p,stored)
    return np.clip((np.asarray(p.shutdown_K)-temp)/(np.asarray(p.shutdown_K)-np.asarray(p.derate_K)),0.,1.)
