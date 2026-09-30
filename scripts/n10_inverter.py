"""Equivalent-DC passive rectifier after gate/control-power loss.

Not a three-phase switching or bought-VESC firmware model. Diode parameters
are explicit sensitivity inputs; zero command still means powered current control.
"""
from dataclasses import dataclass,replace
import math


@dataclass(frozen=True)
class Parameters:
    forward_drop_V: float = 1.2
    resistance_ohm: float = .01

    def __post_init__(self):
        if type(self.forward_drop_V) not in (int,float) or not math.isfinite(self.forward_drop_V) or self.forward_drop_V<0:raise ValueError('Nonnegative diode drop required')
        if type(self.resistance_ohm) not in (int,float) or not math.isfinite(self.resistance_ohm) or self.resistance_ohm<=0:raise ValueError('Positive diode resistance required')


@dataclass(frozen=True)
class State:
    powered: bool = True
    diode_sign: int = 0

    def __post_init__(self):
        if type(self.powered) is not bool or type(self.diode_sign) is not int or self.diode_sign not in (-1,0,1):raise ValueError('Explicit inverter control and diode branch required')
        if self.powered and self.diode_sign:raise ValueError('Powered inverter cannot retain a passive diode branch')


def select(p,state,current,bus,back_emf,isolated):
    if not isinstance(state,State) or any(not math.isfinite(x) for x in (current,bus,back_emf)) or bus<=0 or type(isolated) is not bool:raise ValueError('Complete finite inverter selection inputs required')
    if state.powered or isolated:return replace(state,diode_sign=0)
    if current:return replace(state,diode_sign=1 if current>0 else -1)
    gap=abs(back_emf)-bus-p.forward_drop_V
    if abs(gap)<=64*2.220446049250313e-16*max(1.,bus,abs(back_emf)):
        # At a localized boundary the retained event side decides; away from
        # it the physical voltage/current decide anew.
        return state
    return replace(state,diode_sign=(-1 if back_emf>0 else 1) if gap>0 else 0)
