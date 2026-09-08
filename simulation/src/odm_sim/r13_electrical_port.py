"""Finite electrical stores coupled to the one owned articulated motor rotor.

Midpoint impulse operator at fixed pose. It advances electrical time and
mechanical velocities, not poses; a shared-clock composition must supply
the intervening mechanical evolution. No duplicate electrical rotor state.
"""
from dataclasses import dataclass, replace
import math
import numpy as np
from . import r13_contact_mobility as mechanics
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class State:
    current: float = 0.
    bus: float = 50.
    ocv: float = 50.
    time: float = 0.
    motor_heat: float = 0.
    esc_heat: float = 0.
    battery_heat: float = 0.
    dump_heat: float = 0.
    snubber_heat: float = 0.
    bms_open: bool = False


def energy(c,s):
    return .5*c.inductance*s.current**2+.5*c.bus_capacity*s.bus**2+.5*c.chemical_capacity*(s.ocv**2-c.empty_voltage**2)


def heat(s): return s.motor_heat+s.esc_heat+s.battery_heat+s.dump_heat+s.snubber_heat


def replace_velocities(state,velocity):
    k=mechanics.body._unpack(state.body)
    y=mechanics.body._pack(k[0],k[1],tuple(map(float,velocity[:3])),tuple(map(float,velocity[3:6])),
                          k[4],k[5],tuple(map(float,velocity[6:9])),tuple(map(float,velocity[9:12])))
    return replace(state,body=y,rotor_speeds=tuple(map(float,velocity[12:])))


def network(c,model,mechanical,s,motor,duty,dt,connected,dump,mode,static_contacts=None):
    mass,_,constraint,velocity=mechanics.operators(model,mechanical); size=len(velocity); spin=1+12+motor
    dimension=size+3; matrix=np.zeros((dimension,dimension)); a=np.zeros_like(matrix)
    matrix[0,0]=c.inductance; matrix[1:1+size,1:1+size]=mass
    matrix[-2,-2]=c.bus_capacity; matrix[-1,-1]=c.chemical_capacity
    a[0,0]=-c.motor_resistance; a[0,spin]=-c.kt; a[spin,0]=c.kt; a[spin,spin]=-c.viscous
    if mode=='snubber': a[0,0]-=c.snubber_resistance
    elif mode=='open': a[0,:]=0.; a[spin,0]=0.
    else: a[0,0]-=c.esc_resistance; a[0,-2]=duty; a[-2,0]=-duty
    if connected:
        g=1/c.battery_resistance
        a[-2,-2]-=g; a[-2,-1]+=g; a[-1,-2]+=g; a[-1,-1]-=g
    if dump: a[-2,-2]-=1/c.dump_resistance
    active=[]
    if static_contacts is not None:
        incidence,capacities=static_contacts
        active=mechanics.static_candidates(velocity,incidence,capacities)
    y=np.concatenate(((s.current,),velocity,(s.bus,s.ocv)))
    while True:
        count=3+len(active); joint=np.zeros((count,dimension)); joint[:3,1:1+size]=constraint
        if active: joint[3:,1:1+size]=incidence[:,active].T
        system=np.block([[matrix-dt*a/2,joint.T],[joint,np.zeros((count,count))]])
        # Solve small increments rather than subtracting large charge states.
        solved=np.linalg.solve(system,np.concatenate((dt*(a@y)/2,np.zeros(count))))
        if not active: break
        ratios=[abs(2*solved[dimension+3+i]/dt)/capacities[j] for i,j in enumerate(active)]
        if max(ratios)<=1+1e-12: break
        active.pop(int(np.argmax(ratios)))
    middle=y+solved[:dimension]; z=y+2*solved[:dimension]; current=middle[0]; w=middle[spin]; bus=middle[-2]; ocv=middle[-1]
    ib=(ocv-bus)/c.battery_resistance if connected else 0.
    mechanical=replace_velocities(mechanical,z[1:1+size])
    mechanical=replace(mechanical,constraint_work=mechanical.constraint_work-float(2*solved[dimension:]@(joint@middle)))
    electric=replace(s,current=float(z[0]),bus=float(z[-2]),ocv=float(z[-1]),time=s.time+dt,
                     motor_heat=s.motor_heat+float(dt*(c.motor_resistance*current**2+c.viscous*w*w)),
                     esc_heat=s.esc_heat+(float(dt*c.esc_resistance*current**2) if mode not in ('snubber','open') else 0.),
                     snubber_heat=s.snubber_heat+(float(dt*c.snubber_resistance*current**2) if mode=='snubber' else 0.),
                     battery_heat=s.battery_heat+float(dt*c.battery_resistance*ib*ib),dump_heat=s.dump_heat+(float(dt*bus*bus/c.dump_resistance) if dump else 0.))
    return mechanical,electric


def step(c,model,mechanical,s,motor,duty,dt,*,contactor=True,control_power=True,motor_isolated=False,force_dump=False,static_contacts=None):
    finite(dt,'electrical interval',positive=True); finite(duty,'PWM duty')
    if type(motor) is not int or not 0<=motor<len(model.rotors): raise EnergyError('invalid owned motor index')
    if c.inertia!=model.rotors[motor].inertia: raise EnergyError('electrical metadata disagrees with owned motor inertia')
    if not -1<=duty<=1: raise EnergyError('PWM outside [-1,1]')
    for value in (contactor,control_power,motor_isolated,force_dump,s.bms_open):
        if type(value) is not bool: raise EnergyError('electrical switches must be boolean')
    for key,value in vars(s).items():
        if key!='bms_open': finite(value,key,nonnegative=key.endswith('heat') or key=='time')
    if not 0<s.bus<c.maximum_bus_voltage or not c.empty_voltage<=s.ocv<=c.full_voltage: raise EnergyError('electrical voltage domain')
    if dt>min(c.inductance/(c.motor_resistance+c.esc_resistance+c.snubber_resistance),c.bus_capacity*c.battery_resistance)/2:
        raise EnergyError('unresolved electrical switching timescale')
    current=(s.ocv-s.bus)/c.battery_resistance if contactor and not s.bms_open else 0.
    s=replace(s,bms_open=s.bms_open or current>c.discharge_limit or current < -c.charge_limit)
    connected=contactor and not s.bms_open; dump=force_dump or s.bus>=c.dump_voltage; mode='pwm'
    omega=mechanical.rotor_speeds[motor]
    if motor_isolated: mode='snubber'; duty=0.
    elif not control_power:
        mode='diode'
        if s.current!=0: duty=-math.copysign(1.,s.current)
        elif abs(c.kt*omega)>s.bus: duty=math.copysign(1.,omega)
        else: mode='open'; duty=0.
    new,electric=network(c,model,mechanical,s,motor,duty,dt,connected,dump,mode,static_contacts)
    if mode=='diode' and s.current*electric.current<0:
        lo,hi=0.,dt
        for _ in range(45):
            mid=(lo+hi)/2
            if s.current*network(c,model,mechanical,s,motor,duty,mid,connected,dump,mode,static_contacts)[1].current<0: hi=mid
            else: lo=mid
        event_m,event_e=network(c,model,mechanical,s,motor,duty,hi,connected,dump,mode,static_contacts)
        event_e=replace(event_e,current=0.)
        return step(c,model,event_m,event_e,motor,0.,dt-hi,contactor=contactor,control_power=False,force_dump=force_dump,static_contacts=static_contacts)
    if not 0<electric.bus<c.maximum_bus_voltage or not c.empty_voltage<=electric.ocv<=c.full_voltage:
        raise EnergyError('physical voltage boundary crossed')
    return new,electric
