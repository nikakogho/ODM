"""Explicit electrical branch selection and signed event margins.

This module selects topology only. It never advances time or resets current,
and must be used by an event-localized common-state integrator.
"""
from dataclasses import dataclass, replace
import math
from .stage12a2_energy_ports import EnergyError, finite


@dataclass(frozen=True)
class Controls:
    duty: float = 0.
    contactor: bool = True
    control_power: bool = True
    motor_isolated: bool = False
    force_dump: bool = False
    def __post_init__(self):
        finite(self.duty,'topology duty')
        if not -1<=self.duty<=1: raise EnergyError('topology duty outside range')
        for name in ('contactor','control_power','motor_isolated','force_dump'):
            if type(getattr(self,name)) is not bool: raise EnergyError('topology controls must be boolean')


@dataclass(frozen=True)
class Branches:
    bms_open: bool = False
    dump: bool = False
    motor_mode: str = 'pwm'
    duty: float = 0.
    def __post_init__(self):
        if type(self.bms_open) is not bool or type(self.dump) is not bool: raise EnergyError('topology latches must be boolean')
        if self.motor_mode not in ('pwm','snubber','open','diode'): raise EnergyError('unknown electrical topology')
        finite(self.duty,'branch duty')
        if not -1<=self.duty<=1 or (self.motor_mode in ('snubber','open') and self.duty!=0) or (self.motor_mode=='diode' and abs(self.duty)!=1):
            raise EnergyError('invalid branch duty')


def validate(c,e,omega,release):
    for name,value in (('motor current',e.current),('bus voltage',e.bus),('battery OCV',e.ocv),('rotor speed',omega),('dump release',release)):
        finite(value,name)
    if not 0<release<c.dump_voltage: raise EnergyError('dump hysteresis needs a lower positive release voltage')
    if not 0<e.bus<c.maximum_bus_voltage or not c.empty_voltage<=e.ocv<=c.full_voltage: raise EnergyError('topology physical voltage domain')


def resolve(c,e,omega,controls,previous,release):
    """Resolve initial/command state; continuous crossings still need localization."""
    validate(c,e,omega,release)
    if type(e.bms_open) is not bool: raise EnergyError('invalid owned BMS latch')
    latched=e.bms_open or previous.bms_open
    ib=(e.ocv-e.bus)/c.battery_resistance if controls.contactor and not latched else 0.
    bms=latched or ib>=c.discharge_limit or ib<=-c.charge_limit
    dump=controls.force_dump or (e.bus>release if previous.dump else e.bus>=c.dump_voltage)
    if controls.motor_isolated: mode='snubber'; duty=0.
    elif controls.control_power: mode='pwm'; duty=controls.duty
    elif e.current!=0: mode='diode'; duty=-math.copysign(1.,e.current)
    elif abs(c.kt*omega)>e.bus: mode='diode'; duty=math.copysign(1.,omega)
    else: mode='open'; duty=0.
    return Branches(bms,dump,mode,duty)


def margins(c,e,omega,controls,branches,release):
    """Positive is inside the selected continuous topology; negative crossed."""
    validate(c,e,omega,release); values={}
    if controls.contactor and not branches.bms_open:
        ib=(e.ocv-e.bus)/c.battery_resistance
        values.update(bms_discharge=c.discharge_limit-ib,bms_charge=c.charge_limit+ib)
    if not controls.force_dump:
        values['dump_release' if branches.dump else 'dump_engage']=e.bus-release if branches.dump else c.dump_voltage-e.bus
    if branches.motor_mode=='diode': values['diode_zero']=-branches.duty*e.current
    elif branches.motor_mode=='open':
        if e.current!=0: raise EnergyError('open branch cannot delete nonzero inductive current')
        values['diode_conduction']=e.bus-abs(c.kt*omega)
    return values


def apply_boundary(branches,name):
    """Apply discrete latch changes only; current and energy belong to the owner."""
    if name in ('bms_discharge','bms_charge'): return replace(branches,bms_open=True)
    if name=='dump_engage': return replace(branches,dump=True)
    if name=='dump_release': return replace(branches,dump=False)
    if name in ('diode_zero','diode_conduction'): return branches
    raise EnergyError('unknown electrical boundary')
