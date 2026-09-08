"""Shared-state electrical/gear/contact/body/cable composition for R13.c.

Fixed material only until R13.d. The traction rotor is physically owned but
has no material-feed interface yet. Subflow splitting error is measurable,
not physical heat. No supported-ascent seal is implied by this module.
"""
from dataclasses import dataclass, replace
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from . import r13_body_cable as mechanical
from . import r13_electrical_port as electrical
from . import r13_contact_mobility as contact
from . import r07_motor_gear as gear
from . import r08_circuit as circuit
from . import r06_drive as dry
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Model:
    mechanical: mechanical.Model
    electrical: circuit.Circuit
    gear: gear.Model
    contacts: dry.Drive
    dt: float = .000002
    limiter_behavior: str = 'disconnecting'
    def __post_init__(self):
        finite(self.dt,'shared timestep',positive=True)
        if self.limiter_behavior not in ('friction','disconnecting'): raise EnergyError('unknown limiter behavior')
        if self.limiter_behavior=='disconnecting' and self.contacts.limiter_static<=0: raise EnergyError('disconnecting limiter needs a positive threshold')
        rotors=self.mechanical.rotors
        if len(rotors)!=4: raise EnergyError('owned motor, gear output, intermediate and traction rotors required')
        if rotors[0].inertia!=self.electrical.inertia or rotors[0].inertia!=self.gear.motor_inertia: raise EnergyError('one owned motor inertia required')
        if rotors[1].inertia!=self.gear.output_inertia or tuple(r.inertia for r in rotors[1:])!=self.contacts.inertias:
            raise EnergyError('one owned inertia for every downstream rotor required')
        if self.gear.resistance!=self.electrical.motor_resistance or self.gear.motor_viscous!=self.electrical.viscous:
            raise EnergyError('motor constitutive metadata disagree')
        frequency=math.sqrt(self.gear.stiffness*(1/(self.gear.ratio**2*self.gear.motor_inertia)+1/self.gear.output_inertia))
        if self.dt*frequency>.1: raise EnergyError('unresolved coupled gearbox frequency')


@dataclass(frozen=True)
class Command:
    duty: float = 0.
    clutch: bool = True
    limiter: bool = True
    brake: float = 0.
    contactor: bool = True
    control_power: bool = True
    motor_isolated: bool = False
    force_dump: bool = False
    def __post_init__(self):
        finite(self.duty,'PWM duty'); finite(self.brake,'brake fraction')
        if not -1<=self.duty<=1 or not 0<=self.brake<=1: raise EnergyError('invalid drive command')
        for key in ('clutch','limiter','contactor','control_power','motor_isolated','force_dump'):
            if type(getattr(self,key)) is not bool: raise EnergyError('drive switches must be boolean')


@dataclass(frozen=True)
class State:
    mechanical: mechanical.State
    electrical: electrical.State
    gear_heat: float = 0.
    contact_heat: tuple = (0.,0.,0.)
    tick: int = 0
    motor_temperature: float = 25.
    gear_temperature: float = 25.
    motor_cooling: float = 0.
    gear_cooling: float = 0.
    limiter_tripped: bool = False
    limiter_trip_time: float | None = None
    limiter_trip_window: tuple | None = None


def mesh(model,state):
    q=state.rotor_angles; w=state.rotor_speeds
    return gear.mesh(model.gear,q[0]/model.gear.ratio-q[1],w[0]/model.gear.ratio-w[1])


def inventory(model,state):
    return mechanical.evaluate(model.mechanical,state.mechanical)['energy']+electrical.energy(model.electrical,state.electrical)+mesh(model,state.mechanical)['energy']


def accounted(model,state):
    s=state.mechanical
    return inventory(model,state)+s.cable.heat+s.connector_heat+s.body_heat+electrical.heat(state.electrical)+state.gear_heat+sum(state.contact_heat)-s.constraint_work


def validate(model,state):
    if type(state.tick) is not int or state.tick<0 or len(state.contact_heat)!=3: raise EnergyError('invalid drive state')
    for x in (state.gear_heat,*state.contact_heat): finite(x,'drive heat',nonnegative=True)
    for x in (state.motor_temperature,state.gear_temperature,state.motor_cooling,state.gear_cooling): finite(x,'thermal state')
    expected=state.tick*model.dt
    if state.mechanical.cable.time!=expected or state.electrical.time!=expected: raise EnergyError('drive states do not share the integer clock')
    if type(state.limiter_tripped) is not bool: raise EnergyError('limiter latch must be boolean')
    if state.limiter_tripped:
        if state.limiter_trip_time is None or state.limiter_trip_window is None: raise EnergyError('limiter trip evidence missing')
        if len(state.limiter_trip_window)!=2: raise EnergyError('limiter trip window needs two times')
        for value in state.limiter_trip_window: finite(value,'limiter trip bound',nonnegative=True)
        finite(state.limiter_trip_time,'limiter trip time',nonnegative=True)
        if not 0<=state.limiter_trip_window[0]<=state.limiter_trip_time==state.limiter_trip_window[1]<=expected: raise EnergyError('limiter trip window inconsistent')
    elif state.limiter_trip_time is not None or state.limiter_trip_window is not None: raise EnergyError('unlatched trip evidence')
    mechanical.evaluate(model.mechanical,state.mechanical)


def thermal_interval(temperature,ambient,capacity,conductance,heat,dt):
    """Exact thermal response to this substep's mean dissipated power."""
    a=conductance*dt/capacity
    if a==0: return temperature+heat/capacity,0.
    removed=-math.expm1(-a); gain=removed/a
    fraction=a/2-a*a/6+a**3/24 if abs(a)<1e-4 else 1-gain
    cooling=capacity*(temperature-ambient)*removed+heat*fraction
    updated=temperature-(temperature-ambient)*removed+heat/capacity*gain
    return updated,cooling


def contact_configuration(model,command):
    incidence=np.zeros((16,3)); incidence[13,0]=1.; incidence[14,0]=-1.; incidence[14,1]=1.; incidence[15,1]=-1.; incidence[15,2]=1.
    d=model.contacts
    static=(d.clutch_static if command.clutch else 0.,d.limiter_static if command.limiter else 0.,d.brake*command.brake)
    kinetic=(d.clutch_kinetic if command.clutch else 0.,d.limiter_kinetic if command.limiter else 0.,d.brake*command.brake)
    return incidence,static,kinetic


def contact_step(model,s,command,dt):
    mass,mobility,constraint,velocity=contact.operators(model.mechanical,s)
    incidence,static,kinetic=contact_configuration(model,command)
    row=contact.advance(mobility,velocity,np.zeros(len(velocity)),incidence,static,kinetic,dt)
    return electrical.replace_velocities(s,row['velocity']),row['heat']


def update_limiter(model,state,command):
    """Ideal mechanical threshold/latch, with one-physics-tick event bracket.

    This is not a sensor-based supervisor. Detent travel and release delay
    remain provisional; the threshold check is resolved on the physics clock.
    """
    if model.limiter_behavior!='disconnecting' or state.limiter_tripped or not command.limiter: return state
    s=state.mechanical; torque=mesh(model,s)['torque']; motor=model.electrical.kt*state.electrical.current-model.electrical.viscous*s.rotor_speeds[0]
    free=mechanical.evaluate(model.mechanical,s,(motor-torque/model.gear.ratio,torque,0.,0.))
    d=free['body'].derivative; acceleration=np.array((*d[7:13],*d[20:26],*free['spin_rates']))
    _,mobility,_,velocity=contact.operators(model.mechanical,s); incidence,static,kinetic=contact_configuration(model,command)
    modes,_,_=contact.choose_mode(mobility,velocity,np.zeros(len(velocity)),incidence,static,kinetic,acceleration)
    if modes[1] in (-1,1):
        time=state.tick*model.dt
        return replace(state,limiter_tripped=True,limiter_trip_time=time,limiter_trip_window=(max(0.,time-model.dt),time))
    return state


def step(model,state,command=Command()):
    validate(model,state); state=update_limiter(model,state,command)
    if state.limiter_tripped: command=replace(command,limiter=False)
    dt=model.dt; s=state.mechanical; e=state.electrical
    switches={k:getattr(command,k) for k in ('contactor','control_power','motor_isolated','force_dump')}
    incidence,static,_=contact_configuration(model,command)
    s,e=electrical.step(model.electrical,model.mechanical,s,e,0,command.duty,dt/2,static_contacts=(incidence,static),**switches)
    s,h1=contact_step(model,s,command,dt/2)
    def port(value):
        row=mesh(model,value); torque=row['torque']
        raw=np.array((-torque/model.gear.ratio,torque,0.,0.))
        _,mobility,_,velocity=contact.operators(model.mechanical,value)
        candidates=contact.static_candidates(velocity,incidence,static)
        if candidates:
            free=mechanical.evaluate(model.mechanical,value,tuple(map(float,raw)))
            d=free['body'].derivative
            acceleration=np.array((*d[7:13],*d[20:26],*free['spin_rates']))
            reaction=contact.static_reactions(mobility,acceleration,incidence,static,candidates)
            raw-=incidence[12:]@reaction
        return {'torques':tuple(map(float,raw)),'gear_heat_rate':row['loss']}
    s,stages=mechanical.step(model.mechanical,s,dt,rotor_torques=port,return_stages=True)
    gear_heat=dt*sum(weight*row['port_diagnostics']['gear_heat_rate'] for weight,row in zip((1/6,1/3,1/3,1/6),stages))
    s,h2=contact_step(model,s,command,dt/2)
    s,e=electrical.step(model.electrical,model.mechanical,s,e,0,command.duty,dt/2,static_contacts=(incidence,static),**switches)
    tick=state.tick+1; time=tick*dt
    if max(abs(s.cable.time-time),abs(e.time-time))>1e-12*max(1.,time): raise EnergyError('subflow clock drift')
    # Canonical integer-clock rounding only; no physical coordinates rebuilt.
    s=replace(s,cable=replace(s.cable,time=time)); e=replace(e,time=time)
    g=model.gear
    motor_temperature,motor_cooling=thermal_interval(state.motor_temperature,g.ambient,g.motor_capacity,g.motor_conductance,e.motor_heat-state.electrical.motor_heat,dt)
    gear_temperature,gear_cooling=thermal_interval(state.gear_temperature,g.ambient,g.gear_capacity,g.gear_conductance,gear_heat,dt)
    result=replace(state,mechanical=s,electrical=e,gear_heat=state.gear_heat+gear_heat,
                   contact_heat=tuple(map(float,np.asarray(state.contact_heat)+h1+h2)),tick=tick,
                   motor_temperature=motor_temperature,gear_temperature=gear_temperature,
                   motor_cooling=state.motor_cooling+motor_cooling,gear_cooling=state.gear_cooling+gear_cooling)
    validate(model,result)
    return result


def sources():
    root=Path(__file__).parent
    return {**mechanical.source_manifest(),**{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in
            ('r13_drive_world.py','r13_electrical_port.py','r13_contact_mobility.py','r07_motor_gear.py','r08_circuit.py','r06_drive.py')}}


def snapshot(model,state):
    validate(model,state)
    doc={'kind':'R13C_DRIVE_WORLD','version':2,'hardware_predictive':False,'motion_authorized':False,
         'configuration':mechanical.serialization.digest(mechanical.serialization.plain(model)),
         'sources':sources(),'state':mechanical.serialization.plain(state)}
    doc['integrity']=mechanical.serialization.digest(doc)
    return doc


def restore(model,document):
    doc=json.loads(json.dumps(document,allow_nan=False)); integrity=doc.pop('integrity',None)
    if mechanical.serialization.digest(doc)!=integrity: raise EnergyError('drive snapshot integrity')
    if doc.get('kind')!='R13C_DRIVE_WORLD' or doc.get('version')!=2 or doc.get('hardware_predictive') is not False or doc.get('motion_authorized') is not False:
        raise EnergyError('drive snapshot schema')
    if doc.get('configuration')!=mechanical.serialization.digest(mechanical.serialization.plain(model)) or doc.get('sources')!=sources(): raise EnergyError('stale drive source or configuration')
    values=doc['state']; mvalues=values['mechanical']; c=dict(mvalues['cable'])
    for key in ('positions','velocities'): c[key]=tuple(tuple(row) for row in c[key])
    for key in ('impulse','angular_impulse'): c[key]=tuple(c[key])
    mech=mechanical.State(tuple(mvalues['body']),mechanical.cable.State(**c),mvalues['connector_heat'],mvalues['body_heat'],mvalues['constraint_work'],
                          tuple(mvalues['rotor_angles']),tuple(mvalues['rotor_speeds']),mvalues['rotor_work'])
    state=State(mech,electrical.State(**values['electrical']),values['gear_heat'],tuple(values['contact_heat']),values['tick'],
                values['motor_temperature'],values['gear_temperature'],values['motor_cooling'],values['gear_cooling'],
                values['limiter_tripped'],values['limiter_trip_time'],tuple(values['limiter_trip_window']) if values['limiter_trip_window'] is not None else None)
    if snapshot(model,state)!=document: raise EnergyError('noncanonical drive state')
    return state
