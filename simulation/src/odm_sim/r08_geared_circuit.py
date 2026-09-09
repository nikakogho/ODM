"""Shared electrical/motor/compliant-gear block, fixed housing, linear mesh.

The circuit inertia owns the motor ONCE. Output inertia is a separate physical
rotor, never an output-referred duplicate. No backlash, clutch, reel, body or
unpowered-inverter diode model is implied by this opt-in block.
"""
from dataclasses import dataclass, field, replace
import math
import numpy as np
from .r08_circuit import Circuit
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Model:
    circuit: Circuit = field(default_factory=Circuit)
    ratio: float = 16.
    output_inertia: float = .01
    mesh_stiffness: float = 100.
    mesh_damping: float = .1
    output_viscous: float = .0001

    def __post_init__(self):
        if not isinstance(self.circuit, Circuit): raise EnergyError('Circuit required')
        for key in ('ratio','output_inertia','mesh_stiffness'):
            finite(getattr(self,key),key,positive=True)
        for key in ('mesh_damping','output_viscous'):
            finite(getattr(self,key),key,nonnegative=True)


@dataclass(frozen=True)
class State:
    current: float = 0.
    motor_omega: float = 0.
    output_omega: float = 0.
    mesh_deflection: float = 0.
    bus: float = 50.
    ocv: float = 50.
    time: float = 0.
    motor_angle: float = 0.
    output_angle: float = 0.
    motor_heat: float = 0.
    esc_heat: float = 0.
    battery_heat: float = 0.
    dump_heat: float = 0.
    snubber_heat: float = 0.
    mesh_heat: float = 0.
    output_heat: float = 0.
    load_work: float = 0.
    housing_impulse: float = 0.
    bms_open: bool = False


HEATS=('motor_heat','esc_heat','battery_heat','dump_heat','snubber_heat','mesh_heat','output_heat')


def coordinates(s):
    return np.array((s.current,s.motor_omega,s.output_omega,s.mesh_deflection,s.bus,s.ocv))


def inventory(m,s):
    c=m.circuit
    return (.5*c.inductance*s.current**2+.5*c.inertia*s.motor_omega**2+
            .5*m.output_inertia*s.output_omega**2+.5*m.mesh_stiffness*s.mesh_deflection**2+
            .5*c.bus_capacity*s.bus**2+.5*c.chemical_capacity*(s.ocv**2-c.empty_voltage**2))


def accounted(m,s): return inventory(m,s)+sum(getattr(s,k) for k in HEATS)+s.load_work


def network(m,duty,load,*,connected,dump,isolated):
    """Return physical M ydot=A y+f; useful for independent reference solves."""
    c=m.circuit; n=m.ratio; k=m.mesh_stiffness; d=m.mesh_damping
    mass=np.diag((c.inductance,c.inertia,m.output_inertia,k,c.bus_capacity,c.chemical_capacity))
    a=np.zeros((6,6)); f=np.zeros(6); f[2]=-load
    a[0,0]=-c.motor_resistance; a[0,1]=-c.kt; a[1,0]=c.kt
    a[1,1]=-c.viscous-d/n**2; a[1,2]=d/n; a[1,3]=-k/n
    a[2,1]=d/n; a[2,2]=-d-m.output_viscous; a[2,3]=k
    a[3,1]=k/n; a[3,2]=-k
    if isolated: a[0,0]-=c.snubber_resistance
    else:
        a[0,0]-=c.esc_resistance; a[0,4]=duty; a[4,0]=-duty
    if connected:
        g=1/c.battery_resistance
        a[4,4]-=g; a[4,5]+=g; a[5,4]+=g; a[5,5]-=g
    if dump: a[4,4]-=1/c.dump_resistance
    return mass,a,f


def step(m,s,duty,load,dt,*,contactor=True,motor_isolated=False,force_dump=False):
    c=m.circuit
    for value,name in ((dt,'dt'),(duty,'duty'),(load,'load')): finite(value,name)
    if not -1<=duty<=1 or dt<=0: raise EnergyError('Invalid duty/timestep')
    for value in (contactor,motor_isolated,force_dump,s.bms_open):
        if type(value) is not bool: raise EnergyError('Boolean switch required')
    for key,value in vars(s).items():
        if key!='bms_open': finite(value,key,nonnegative=key in (*HEATS,'time'))
    def voltage_domain(state):
        if not c.empty_voltage<=state.ocv<=c.full_voltage or not 0<state.bus<c.maximum_bus_voltage:
            raise EnergyError('Physical voltage domain exceeded')
    voltage_domain(s)
    electrical=min(c.inductance/(c.motor_resistance+c.esc_resistance+c.snubber_resistance),c.bus_capacity*c.battery_resistance)/2
    frequency=math.sqrt(m.mesh_stiffness*(1/(m.ratio**2*c.inertia)+1/m.output_inertia))
    if dt>electrical or dt*frequency>.1: raise EnergyError('Unresolved electrical/mechanical timescale')
    ib=(s.ocv-s.bus)/c.battery_resistance if contactor and not s.bms_open else 0.
    trip=ib>c.discharge_limit or ib < -c.charge_limit
    opened=s.bms_open or trip; connected=contactor and not opened
    dump=force_dump or s.bus>=c.dump_voltage
    mass,a,f=network(m,duty,load,connected=connected,dump=dump,isolated=motor_isolated)
    y=coordinates(s)
    # Solve for a small increment, not a large absolute chemical state. The
    # latter repeatedly rounds OCV while resolving much smaller energy flows.
    change=np.linalg.solve(mass-dt*a/2,dt*(a@y+f))
    mid=y+change/2
    z=y+change
    i,wm,wo,delta,v,ocv=map(float,mid)
    rate=wm/m.ratio-wo; torque=m.mesh_stiffness*delta+m.mesh_damping*rate
    ib=(ocv-v)/c.battery_resistance if connected else 0.
    # Fixed-housing reaction: stator + bearings + non-unit gear ratio.
    housing=-c.kt*i+c.viscous*wm+m.output_viscous*wo+torque*(1/m.ratio-1)
    result=replace(s,current=float(z[0]),motor_omega=float(z[1]),output_omega=float(z[2]),
                   mesh_deflection=float(z[3]),bus=float(z[4]),ocv=float(z[5]),time=s.time+dt,
                   motor_angle=s.motor_angle+wm*dt,output_angle=s.output_angle+wo*dt,
                   motor_heat=s.motor_heat+dt*(c.motor_resistance*i*i+c.viscous*wm*wm),
                   esc_heat=s.esc_heat+(0 if motor_isolated else dt*c.esc_resistance*i*i),
                   snubber_heat=s.snubber_heat+(dt*c.snubber_resistance*i*i if motor_isolated else 0),
                   battery_heat=s.battery_heat+dt*c.battery_resistance*ib*ib,
                   dump_heat=s.dump_heat+(dt*v*v/c.dump_resistance if dump else 0),
                   mesh_heat=s.mesh_heat+dt*m.mesh_damping*rate*rate,
                   output_heat=s.output_heat+dt*m.output_viscous*wo*wo,
                   load_work=s.load_work+dt*load*wo,housing_impulse=s.housing_impulse+dt*housing,
                   bms_open=opened)
    voltage_domain(result)
    return result
