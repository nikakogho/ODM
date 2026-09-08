"""Opt-in, stateless DOP853 increments for the common fixed-mode equations.

This does not select contact or electrical modes. Their existing event owners
still reject and localize every topology crossing. Integrating increments
avoids losing tiny battery updates in the large absolute chemical state.
"""
from dataclasses import dataclass
import numpy as np
from scipy.integrate import solve_ivp
from .stage12a2_energy_ports import EnergyError, finite


@dataclass(frozen=True)
class Settings:
    rtol: float = 1e-7
    atol: float = 1e-10
    max_step: float = 1e-4
    wave_fraction: float = .5
    evaluation_budget: int = 10000

    def __post_init__(self):
        for name in ('rtol','atol','max_step','wave_fraction'):
            finite(getattr(self,name),name,positive=True)
        if not 1e-12<=self.rtol<=1e-3: raise EnergyError('adaptive relative tolerance outside qualified search range')
        if self.wave_fraction>1.: raise EnergyError('adaptive wave fraction exceeds one crossing')
        if type(self.evaluation_budget) is not int or self.evaluation_budget<1: raise EnergyError('invalid adaptive evaluation budget')


def increment(settings,y,dt,rhs,maximum_step):
    """Return a fresh increment; neither cached history nor hidden restart state.

    atol is in each packed coordinate's native SI unit, including the radian
    and quaternion coordinates. This explicit uniform floor is provisional;
    useful-case qualification must assess each observable, not just this norm.
    Relative error scales with the full state, not solely the tiny increment.
    """
    finite(dt,'adaptive duration',positive=True); finite(maximum_step,'adaptive maximum step',positive=True)
    y=np.asarray(y,dtype=float)
    if y.ndim!=1 or not np.all(np.isfinite(y)): raise EnergyError('invalid adaptive initial vector')
    calls=0
    def fun(t,delta):
        nonlocal calls
        if calls>=settings.evaluation_budget: raise EnergyError('adaptive force evaluation budget exhausted')
        calls+=1
        result=np.asarray(rhs(y+delta,float(t/dt)),dtype=float)
        if result.shape!=y.shape or not np.all(np.isfinite(result)): raise EnergyError('invalid adaptive derivative')
        return result
    # The increment formulation needs the absolute-state relative scale in
    # its absolute tolerance. This avoids a spurious demand for relative
    # accuracy on a coordinate whose increment is near zero.
    floor=settings.atol+settings.rtol*np.abs(y)
    result=solve_ivp(fun,(0.,dt),np.zeros_like(y),method='DOP853',
                     rtol=settings.rtol,atol=floor,max_step=min(settings.max_step,maximum_step,dt))
    if not result.success: raise EnergyError('adaptive integration failed: '+result.message)
    return result.y[:,-1]
