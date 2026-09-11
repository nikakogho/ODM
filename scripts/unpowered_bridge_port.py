"""DC-equivalent passive diode bridge port, not a resolved 3-phase inverter."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Bridge:
    diode_drop_V:float=.7
    conducting_resistance_ohm:float=.01

    def __post_init__(self):
        if any(type(v) not in (int,float) or not np.isfinite(v) or v<0 for v in vars(self).values()):raise ValueError('Nonnegative assumed diode parameters')


class Transition(Exception):pass


def voltage_roundoff(emf,bus):return 32*np.finfo(float).eps*max(1.,abs(emf),abs(bus))


def evaluate(bridge,circuit,current,motor_speed,bus_voltage,*,selected=None,probe=False):
    if not isinstance(bridge,Bridge) or any(not np.isfinite(v) for v in (current,motor_speed,bus_voltage)) or bus_voltage<=0:raise ValueError('Finite diode port state and positive bus')
    emf=circuit.kt*motor_speed;clamp=bus_voltage+2*bridge.diode_drop_V;roundoff=voltage_roundoff(emf,bus_voltage)
    if selected is None:mode=1 if current>0 else -1 if current<0 else -1 if emf>clamp+roundoff else 1 if emf<-clamp-roundoff else 0
    else:
        if type(selected) is not int or selected not in (-1,0,1):raise ValueError('Known blocked or conducting diode mode')
        mode=selected
    if mode==0:
        if current!=0 or abs(emf)>clamp+roundoff:raise Transition('blocked diode constraint violated')
        terminal=emf;dc=0.;heat=0.;di=0.
    else:
        if current*mode<0 and not probe:raise Transition('diode current crossed zero')
        terminal=-mode*clamp-bridge.conducting_resistance_ohm*current;dc=-mode*current;heat=2*bridge.diode_drop_V*mode*current+bridge.conducting_resistance_ohm*current**2
        di=(terminal-circuit.motor_resistance*current-emf)/circuit.inductance
    return dict(mode=mode,current_rate=float(di),terminal_voltage=float(terminal),dc_current=float(dc),diode_heat_rate=float(heat),power_residual=float(bus_voltage*dc-terminal*current-heat),scope='Passive DC-equivalent rectification port with assumed diode drop/resistance. No three-phase commutation, switching parasitics, transistor rating or hardware validation.')
