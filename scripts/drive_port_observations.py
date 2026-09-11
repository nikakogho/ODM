"""Electrical port receipts; unspecified hardware limits remain unknown."""
from dataclasses import dataclass
import numpy as np
from simulation.src.odm_sim import r08_geared_circuit as geared


@dataclass(frozen=True)
class Limits:
    phase_current_A:float|None=None
    motor_terminal_voltage_V:float|None=None
    snubber_peak_power_W:float|None=None

    def __post_init__(self):
        if any(v is not None and (type(v) not in (int,float) or not np.isfinite(v) or v<=0) for v in vars(self).values()):raise ValueError('Positive explicit hardware limits or unknown')


def observe(model,state,duty,*,connected=True,isolated=False,dump=False,limits=Limits()):
    y=np.asarray(state,dtype=float)
    if not isinstance(model,geared.Model) or not isinstance(limits,Limits) or y.shape!=(6,) or not np.all(np.isfinite(y)) or type(duty) not in (int,float) or not -1<=duty<=1 or any(type(v) is not bool for v in (connected,isolated,dump)):raise ValueError('Complete electrical port observation')
    i,wm,wo,delta,bus,ocv=y;c=model.circuit;mass,a,b=geared.network(model,duty,0.,connected=connected,isolated=isolated,dump=dump);dy=(a@y+b)/np.diag(mass)
    terminal=-c.snubber_resistance*i if isolated else duty*bus-c.esc_resistance*i
    ib=(ocv-bus)/c.battery_resistance if connected else 0.;dc=0. if isolated else duty*i;dump_current=bus/c.dump_resistance if dump else 0.;snubber=c.snubber_resistance*i*i if isolated else 0.
    values=dict(phase_current_A=float(i),motor_terminal_voltage_V=float(terminal),snubber_peak_power_W=float(snubber))
    verdicts={key:'unknown' if bound is None else 'within_declared_limit' if abs(values[key])<=bound else 'exceeds_declared_limit' for key,bound in vars(limits).items()}
    return dict(**values,battery_current_A=float(ib),inverter_dc_current_A=float(dc),inductor_energy_J=float(.5*c.inductance*i*i),motor_kvl_residual=float(terminal-c.motor_resistance*i-c.kt*wm-c.inductance*dy[0]),bus_kcl_residual=float(ib-dc-dump_current-c.bus_capacity*dy[4]),limits=verdicts,scope='Receipts of the assumed averaged circuit. Not transistor voltage, diode commutation, PWM ripple, parasitic or avalanche qualification. Motor isolation and battery disconnection are distinct topologies.')
