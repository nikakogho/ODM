"""Energy-consistent battery, finite DC bus, inverter and inductive motor.

Battery is a linear OCV-versus-charge surrogate. Midpoint solves the physical
linear network, preserving passive work balance at each accepted substep.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Circuit:
    inductance: float = .001
    motor_resistance: float = .15
    esc_resistance: float = .01
    inertia: float = .002
    viscous: float = .0001
    bus_capacity: float = .01
    battery_capacity_ah: float = 9.
    empty_voltage: float = 42.
    full_voltage: float = 58.8
    battery_resistance: float = .1
    discharge_limit: float = 90.
    charge_limit: float = 9.
    dump_resistance: float = 2.
    dump_voltage: float = 59.
    maximum_bus_voltage: float = 80.
    snubber_resistance: float = 2.

    def __post_init__(self):
        for name,value in vars(self).items(): finite(value,name,positive=True)
        if not self.empty_voltage<self.full_voltage<self.maximum_bus_voltage: raise EnergyError('battery voltage order')
        if not self.dump_voltage<self.maximum_bus_voltage: raise EnergyError('dump threshold')

    @property
    def kt(self): return 60/(2*math.pi*140)

    @property
    def chemical_capacity(self): return self.battery_capacity_ah*3600/(self.full_voltage-self.empty_voltage)


@dataclass(frozen=True)
class State:
    current: float = 0.
    omega: float = 0.
    bus: float = 50.
    ocv: float = 50.
    time: float = 0.
    angle: float = 0.
    motor_heat: float = 0.
    esc_heat: float = 0.
    battery_heat: float = 0.
    dump_heat: float = 0.
    snubber_heat: float = 0.
    load_work: float = 0.
    bms_open: bool = False


def inventory(circuit,state):
    return (.5*circuit.inductance*state.current**2+.5*circuit.inertia*state.omega**2+
            .5*circuit.bus_capacity*state.bus**2+
            .5*circuit.chemical_capacity*(state.ocv**2-circuit.empty_voltage**2))


def accounted(circuit,state):
    return inventory(circuit,state)+sum(getattr(state,k) for k in ('motor_heat','esc_heat','battery_heat','dump_heat','snubber_heat','load_work'))


def _network(c,s,duty,load,dt,connected,dump,mode):
    mass=np.diag((c.inductance,c.inertia,c.bus_capacity,c.chemical_capacity))
    a=np.zeros((4,4)); forcing=np.zeros(4)
    a[0,0]=-c.motor_resistance; a[0,1]=-c.kt; a[1,0]=c.kt; a[1,1]=-c.viscous
    forcing[1]=-load
    if mode=='snubber': a[0,0]-=c.snubber_resistance
    elif mode=='open': a[0,:]=0.; a[1,0]=0.
    else:
        a[0,0]-=c.esc_resistance; a[0,2]=duty; a[2,0]=-duty
    if connected:
        conductance=1/c.battery_resistance
        a[2,2]-=conductance; a[2,3]+=conductance; a[3,2]+=conductance; a[3,3]-=conductance
    if dump: a[2,2]-=1/c.dump_resistance
    y=np.array((s.current,s.omega,s.bus,s.ocv))
    middle=np.linalg.solve(mass-dt*a/2,mass@y+dt*forcing/2)
    z=2*middle-y; current,w,v,ocv=map(float,middle)
    ib=(ocv-v)/c.battery_resistance if connected else 0.
    return replace(s,current=float(z[0]),omega=float(z[1]),bus=float(z[2]),ocv=float(z[3]),time=s.time+dt,
                   angle=s.angle+w*dt,load_work=s.load_work+load*w*dt,
                   motor_heat=s.motor_heat+dt*(c.motor_resistance*current**2+c.viscous*w*w),
                   esc_heat=s.esc_heat+(dt*c.esc_resistance*current**2 if mode not in ('snubber','open') else 0),
                   snubber_heat=s.snubber_heat+(dt*c.snubber_resistance*current**2 if mode=='snubber' else 0),
                   battery_heat=s.battery_heat+dt*c.battery_resistance*ib*ib,
                   dump_heat=s.dump_heat+(dt*v*v/c.dump_resistance if dump else 0))


def step(c,s,duty,load,dt,*,contactor=True,control_power=True,motor_isolated=False,force_dump=False):
    finite(dt,'dt',positive=True); finite(duty,'duty'); finite(load,'load')
    if not -1<=duty<=1: raise EnergyError('PWM duty outside [-1,1]')
    for b in (contactor,control_power,motor_isolated,force_dump,s.bms_open):
        if type(b) is not bool: raise EnergyError('circuit switches must be boolean')
    for name,value in vars(s).items():
        if name!='bms_open': finite(value,name)
    for name in ('time','motor_heat','esc_heat','battery_heat','dump_heat','snubber_heat'):
        finite(getattr(s,name),name,nonnegative=True)
    if not c.empty_voltage<=s.ocv<=c.full_voltage or not 0<s.bus<c.maximum_bus_voltage:
        raise EnergyError('circuit outside voltage domain')
    # Bound switching resolution even though the linear midpoint network is
    # unconditionally stable; coarse steps can miss protection threshold peaks.
    if dt>min(c.inductance/(c.motor_resistance+c.esc_resistance+c.snubber_resistance),c.bus_capacity*c.battery_resistance)/2:
        raise EnergyError('unresolved electrical event timescale')
    ib=(s.ocv-s.bus)/c.battery_resistance if contactor and not s.bms_open else 0.
    trip=ib>c.discharge_limit or ib < -c.charge_limit
    s=replace(s,bms_open=s.bms_open or trip)
    connected=contactor and not s.bms_open
    dump=force_dump or s.bus>=c.dump_voltage
    mode='pwm'
    if motor_isolated: mode='snubber'; duty=0.
    elif not control_power:
        mode='diode'
        if s.current!=0: duty=-math.copysign(1.,s.current)
        elif abs(c.kt*s.omega)>s.bus: duty=math.copysign(1.,s.omega)
        else: mode='open'; duty=0.
    trial=_network(c,s,duty,load,dt,connected,dump,mode)
    if mode=='diode' and s.current*trial.current<0:
        lo,hi=0.,dt
        for _ in range(45):
            mid=(lo+hi)/2
            if s.current*_network(c,s,duty,load,mid,connected,dump,mode).current<0: hi=mid
            else: lo=mid
        event=replace(_network(c,s,duty,load,hi,connected,dump,mode),current=0.)
        return step(c,event,0,load,dt-hi,contactor=contactor,control_power=False,motor_isolated=False,force_dump=force_dump)
    if not 0<trial.bus<c.maximum_bus_voltage or not c.empty_voltage<=trial.ocv<=c.full_voltage:
        raise EnergyError('physical voltage limit crossed; resolve protection or stop scenario')
    return trial
