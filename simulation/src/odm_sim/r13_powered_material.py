"""Common-stage electrical/gear/articulated material reference, fixed topology.

Switching thresholds are explicit guards until the topology-event layer is
joined. No implicit power-loss behavior or limiter latch is claimed here.
"""
from dataclasses import dataclass, field, replace, asdict
import hashlib
import math
from pathlib import Path
import sys
import numpy as np
from . import r13_articulated_hybrid as mechanical
from . import r13_electrical_port as electrical
from . import r08_circuit as circuit
from . import r07_motor_gear as gear
from . import r13_adaptive_trial as adaptive_trial
from .stage12a2_energy_ports import EnergyError, finite


class TopologyBoundary(EnergyError):
    def __init__(self,boundary):
        self.boundary=boundary
        super().__init__({'bms_discharge':'BMS topology discharge','bms_charge':'BMS topology charge',
                          'dump_engage':'dump topology engagement','dump_release':'dump topology release',
                          'diode_zero':'diode current zero','diode_conduction':'diode conduction'}[boundary]+' requires localization')


class LimiterBoundary(EnergyError):
    def __init__(self): super().__init__('mechanical disconnecting limiter requires localization')


@dataclass(frozen=True)
class Model(mechanical.Model):
    circuit: circuit.Circuit = field(default_factory=circuit.Circuit)
    gear: gear.Model = field(default_factory=gear.Model)
    limiter_link: int | None = None
    motor_resistance_temperature_coefficient: float = 0.
    motor_resistance_reference_temperature: float = 25.
    compensate_battery_updates: bool = False
    adaptive: adaptive_trial.Settings | None = None
    def __post_init__(self):
        super().__post_init__()
        if self.adaptive is not None and not isinstance(self.adaptive,adaptive_trial.Settings): raise EnergyError('invalid adaptive settings')
        if type(self.compensate_battery_updates) is not bool: raise EnergyError('battery compensation flag must be boolean')
        finite(self.motor_resistance_temperature_coefficient,'motor resistance temperature coefficient',nonnegative=True)
        finite(self.motor_resistance_reference_temperature,'motor resistance reference temperature')
        if self.motor_resistance_reference_temperature<=-273.15: raise EnergyError('resistance reference below absolute zero')
        if self.gear.ambient<=-273.15: raise EnergyError('ambient below absolute zero')
        if len(self.rotors)!=3: raise EnergyError('powered material requires motor, gear output and intermediate rotors')
        if self.rotors[0].inertia!=self.circuit.inertia or self.rotors[0].inertia!=self.gear.motor_inertia or self.rotors[1].inertia!=self.gear.output_inertia:
            raise EnergyError('powered rotor inertia metadata disagree')
        if self.circuit.motor_resistance!=self.gear.resistance or self.circuit.viscous!=self.gear.motor_viscous:
            raise EnergyError('powered motor constitutive metadata disagree')
        if np.linalg.norm(np.array(self.rotors[0].axis_local)-self.rotors[1].axis_local)>1e-12:
            raise EnergyError('parallel-axis gearbox reference requires aligned axes')
        if self.limiter_link is not None:
            if type(self.limiter_link) is not int or not 0<=self.limiter_link<len(self.dry_links): raise EnergyError('invalid disconnecting limiter link')
            if self.dry_links[self.limiter_link].static_capacity<=0: raise EnergyError('disconnecting limiter needs positive trip capacity')


@dataclass(frozen=True)
class State(mechanical.State):
    electrical: electrical.State = field(default_factory=electrical.State)
    gear_heat: float = 0.
    limiter_tripped: bool = False
    limiter_trip_bracket: tuple | None = None
    motor_temperature: float = 25.
    gear_temperature: float = 25.
    motor_cooling: float = 0.
    gear_cooling: float = 0.
    ocv_roundoff: float = 0.  # Numerical Kahan accumulator, never heat/energy.


@dataclass(frozen=True)
class Command:
    duty: float = 0.
    battery_connected: bool = True
    dump: bool = False
    mode: str = 'pwm'
    dump_release: float | None = None
    localization_probe: bool = False
    inventory_probe: bool = False
    def __post_init__(self):
        finite(self.duty,'powered PWM duty')
        if not -1<=self.duty<=1: raise EnergyError('powered duty outside range')
        if type(self.battery_connected) is not bool or type(self.dump) is not bool: raise EnergyError('powered switches must be boolean')
        if self.mode not in ('pwm','snubber','diode','open'): raise EnergyError('topology not implemented in fixed-topology reference')
        if self.mode in ('snubber','open') and self.duty!=0: raise EnergyError('isolated/open motor cannot receive PWM')
        if self.mode=='diode' and abs(self.duty)!=1: raise EnergyError('passive diode duty must select a rail')
        if self.dump_release is not None: finite(self.dump_release,'dump release',positive=True)
        if type(self.localization_probe) is not bool: raise EnergyError('invalid localization probe flag')
        if type(self.inventory_probe) is not bool: raise EnergyError('invalid inventory probe flag')


ELECTRICAL_FIELDS=('current','bus','ocv','motor_heat','esc_heat','battery_heat','dump_heat','snubber_heat')
POWER_FIELDS=('gear_heat','motor_temperature','gear_temperature','motor_cooling','gear_cooling')


def motor_resistance(model,state):
    value=model.circuit.motor_resistance*(1+model.motor_resistance_temperature_coefficient*(state.motor_temperature-model.motor_resistance_reference_temperature))
    finite(value,'temperature-adjusted winding resistance',positive=True)
    return value


def compensated_increment(value,increment,correction):
    adjusted=increment-correction; result=value+adjusted
    return result,(result-value)-adjusted


def thermal_partition(model,state):
    """Each expression is constant: C*T + exchanged heat - generated heat."""
    return np.array((model.gear.motor_capacity*state.motor_temperature+state.motor_cooling-state.electrical.motor_heat,
                     model.gear.gear_capacity*state.gear_temperature+state.gear_cooling-state.gear_heat))


def validate(model,state,*,_stage=False):
    mechanical.validate(model,state,_stage=_stage)
    if state.electrical.time!=state.material.time: raise EnergyError('powered states do not share one clock')
    if type(state.electrical.bms_open) is not bool: raise EnergyError('invalid BMS latch')
    for key in ELECTRICAL_FIELDS: finite(getattr(state.electrical,key),key,nonnegative=key.endswith('heat'))
    finite(state.ocv_roundoff,'battery update roundoff')
    if abs(state.ocv_roundoff)>math.ulp(state.electrical.ocv): raise EnergyError('invalid battery update roundoff magnitude')
    if not model.compensate_battery_updates and state.ocv_roundoff!=0.: raise EnergyError('cannot discard active battery accumulator')
    finite(state.gear_heat,'gear heat',nonnegative=True)
    for key in POWER_FIELDS[1:]: finite(getattr(state,key),key)
    if min(state.motor_temperature,state.gear_temperature)<=-273.15: raise EnergyError('temperature below absolute zero')
    motor_resistance(model,state)
    if type(state.limiter_tripped) is not bool: raise EnergyError('invalid mechanical limiter latch')
    if state.limiter_tripped:
        if model.limiter_link is None or state.limiter_trip_bracket is None or len(state.limiter_trip_bracket)!=2: raise EnergyError('missing mechanical limiter trip evidence')
        for x in state.limiter_trip_bracket: finite(x,'limiter trip clock',nonnegative=True)
        if not state.limiter_trip_bracket[0]<=state.limiter_trip_bracket[1]<=state.material.time: raise EnergyError('invalid mechanical limiter trip clock')
    elif state.limiter_trip_bracket is not None: raise EnergyError('unlatched mechanical limiter trip evidence')
    c=model.circuit; e=state.electrical
    if not 0<e.bus<c.maximum_bus_voltage or not c.empty_voltage<=e.ocv<=c.full_voltage:
        raise EnergyError('powered physical voltage boundary')


def mesh(model,state):
    return gear.mesh(model.gear,state.rotor_angles[0]/model.gear.ratio-state.rotor_angles[1],
                     state.rotor_speeds[0]/model.gear.ratio-state.rotor_speeds[1])


def evaluate(model,state,inputs=None,selected=None,known_zero=(),exclude=(),*,_stage=False):
    validate(model,state,_stage=_stage)
    command=Command() if inputs is None else (inputs(state) if callable(inputs) else inputs)
    if not isinstance(command,Command): raise EnergyError('powered input must be an explicit Command')
    c=model.circuit; e=state.electrical; w=state.rotor_speeds[0]; contact=mesh(model,state)
    connected=command.battery_connected and not e.bms_open
    ib=(e.ocv-e.bus)/c.battery_resistance if connected else 0.
    if command.dump_release is not None and command.dump_release>=c.dump_voltage: raise EnergyError('invalid dump hysteresis')
    if command.mode=='open' and e.current!=0: raise EnergyError('open branch cannot delete inductive current')
    if not command.localization_probe:
        if ib>c.discharge_limit: raise TopologyBoundary('bms_discharge')
        if ib < -c.charge_limit: raise TopologyBoundary('bms_charge')
        if not command.dump and e.bus>=c.dump_voltage: raise TopologyBoundary('dump_engage')
        if command.dump and command.dump_release is not None and e.bus<command.dump_release: raise TopologyBoundary('dump_release')
        if command.mode=='diode' and command.duty*e.current>0: raise TopologyBoundary('diode_zero')
        if command.mode=='open' and abs(c.kt*w)>e.bus: raise TopologyBoundary('diode_conduction')
    duty=command.duty; conducting=command.mode in ('pwm','diode')
    winding_resistance=motor_resistance(model,state)
    resistance=winding_resistance+(c.esc_resistance if conducting else c.snubber_resistance)
    motor_torque=c.kt*e.current-c.viscous*w
    torques=(motor_torque-contact['torque']/model.gear.ratio,contact['torque'],0.)
    effective=model
    if model.limiter_link is not None and state.limiter_tripped:
        links=list(model.dry_links); links[model.limiter_link]=replace(links[model.limiter_link],static_capacity=0.,kinetic_capacity=0.)
        effective=replace(model,dry_links=tuple(links),limiter_link=None)
    try:
        row=mechanical.evaluate(effective,state,{'torques':torques},selected,known_zero,exclude,_inventory_probe=command.inventory_probe)
    except mechanical.Transition as failure:
        # Identify an actual limiter overload before the generic contact engine
        # starts a second nested event search. Other contact transitions retain
        # their original localization path and force certificate.
        if (failure.reason=='capacity_or_normal_limit' and model.limiter_link is not None and
                not state.limiter_tripped and not command.localization_probe and selected is not None):
            zeros=tuple(k for k,mode in enumerate(selected) if mode==0)
            candidate=mechanical.evaluate(effective,state,{'torques':torques},None,zeros,_inventory_probe=command.inventory_probe)
            if candidate['modes'][model.contact.order+1+model.limiter_link] in (-1,1): raise LimiterBoundary() from failure
        raise
    if model.limiter_link is not None and not state.limiter_tripped and not command.localization_probe:
        if row['modes'][model.contact.order+1+model.limiter_link] in (-1,1): raise LimiterBoundary()
    internal_power=float(np.dot(torques,state.rotor_speeds))
    rates=np.array(((duty*e.bus-resistance*e.current-c.kt*w)/c.inductance if command.mode!='open' else 0.,
                    (ib-duty*e.current-(e.bus/c.dump_resistance if command.dump else 0.))/c.bus_capacity,
                    -ib/c.chemical_capacity,
                    winding_resistance*e.current**2+c.viscous*w*w,
                    c.esc_resistance*e.current**2 if conducting else 0.,
                    c.battery_resistance*ib*ib,e.bus**2/c.dump_resistance if command.dump else 0.,
                    c.snubber_resistance*e.current**2 if command.mode=='snubber' else 0.))
    electric_rate=c.inductance*e.current*rates[0]+c.bus_capacity*e.bus*rates[1]+c.chemical_capacity*e.ocv*rates[2]
    gear_rate=contact['torque']*(state.rotor_speeds[0]/model.gear.ratio-state.rotor_speeds[1])-contact['loss']
    motor_cooling=model.gear.motor_conductance*(state.motor_temperature-model.gear.ambient)
    gear_cooling=model.gear.gear_conductance*(state.gear_temperature-model.gear.ambient)
    thermal_rates=np.array(((rates[3]-motor_cooling)/model.gear.motor_capacity,
                            (contact['loss']-gear_cooling)/model.gear.gear_capacity,motor_cooling,gear_cooling))
    row.update(mechanical_energy_rate=row['energy_rate'],energy_rate=row['energy_rate']+electric_rate+gear_rate,
               energy=row['energy']+electrical.energy(c,e)+contact['energy'],
               external_power=row['external_power']-internal_power,electrical_rates=rates,gear_heat_power=contact['loss'],
               electrical_heat_power=float(sum(rates[3:])),internal_mechanical_port_power=internal_power,
               battery_current=ib,mesh=contact,thermal_rates=thermal_rates,winding_resistance=winding_resistance)
    return row


def accounted(model,state):
    return mechanical.accounted(model,state)+electrical.energy(model.circuit,state.electrical)+electrical.heat(state.electrical)+mesh(model,state)['energy']+state.gear_heat


def packed(state):
    return np.r_[mechanical.packed(state),[getattr(state.electrical,k) for k in ELECTRICAL_FIELDS],[getattr(state,k) for k in POWER_FIELDS]]


def unpacked(model,template,z,time):
    count=len(ELECTRICAL_FIELDS)+len(POWER_FIELDS)
    state=mechanical.unpacked(model,template,z[:-count],time)
    electric_values=dict(zip(ELECTRICAL_FIELDS,map(float,z[-count:-len(POWER_FIELDS)])))
    power_values=dict(zip(POWER_FIELDS,map(float,z[-len(POWER_FIELDS):])))
    electric=replace(template.electrical,time=time,**electric_values)
    return replace(state,electrical=electric,**power_values)


def trial(model,state,dt,inputs):
    y=packed(state); nv=len(state.material.v); world=mechanical.world
    internal_dt=dt
    if model.adaptive is not None:
        _,local,_,_=world.local_view(model.material,state.material)
        crossing=mechanical.chain.minimum_interval(model.material,local.q)/np.sqrt(model.material.cable.ea/model.material.cable.density)
        frequency=np.sqrt(model.gear.stiffness*(1/(model.gear.ratio**2*model.gear.motor_inertia)+1/model.gear.output_inertia))
        electrical_time=min(model.circuit.inductance/(motor_resistance(model,state)+model.circuit.esc_resistance+model.circuit.snubber_resistance),model.circuit.bus_capacity*model.circuit.battery_resistance)
        thermal_times=[capacity/conductance for capacity,conductance in ((model.gear.motor_capacity,model.gear.motor_conductance),(model.gear.gear_capacity,model.gear.gear_conductance)) if conductance>0]
        internal_dt=float(min(dt,model.adaptive.max_step,.9*model.adaptive.wave_fraction*crossing,electrical_time/10,.05/frequency,*[t/10 for t in thermal_times]))
    def rhs(z,f):
        current=unpacked(model,state,z,state.material.time+f*dt)
        row=evaluate(model,current,inputs,selected=state.modes,_stage=True); a=row['acceleration']
        mechanical.boundary_timestep(model,current,row,internal_dt)
        if model.adaptive is not None:
            _,local,_,_=world.local_view(model.material,current.material)
            if internal_dt*np.sqrt(model.material.cable.ea/model.material.cable.density)>model.adaptive.wave_fraction*mechanical.chain.minimum_interval(model.material,local.q)*(1+1e-12):
                raise EnergyError('adaptive material interval shrank beyond internal cap; reduce macrostep')
            if internal_dt>model.circuit.inductance/(motor_resistance(model,current)+model.circuit.esc_resistance+model.circuit.snubber_resistance)/10:
                raise EnergyError('adaptive temperature-adjusted electrical cap exceeded')
        qdot=np.r_[current.material.v[:9],world.body.quat_derivative_world(current.material.q[9:13],current.material.v[9:12]),current.material.v[12:]]
        lower_qdot=(*current.lower.velocity,*world.body.quat_derivative_world(current.lower.quaternion,current.lower.omega))
        return np.r_[qdot,a[:nv],lower_qdot,a[nv:nv+6],current.rotor_speeds,a[nv+6:],
                     row['external_power'],row['constraint_power'],row['friction_power_loss'],row['joint_heat_power'],row['static_power'],row['boundary_heat_power'],
                     row['electrical_rates'],row['gear_heat_power'],row['thermal_rates']]
    if model.adaptive is None:
        k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
        increment=dt*(k1+2*k2+2*k3+k4)/6
    else:
        increment=adaptive_trial.increment(model.adaptive,y,dt,rhs,internal_dt)
    result=unpacked(model,state,y+increment,state.material.time+dt)
    if model.compensate_battery_updates:
        index=len(mechanical.packed(state))+ELECTRICAL_FIELDS.index('ocv')
        value,correction=compensated_increment(state.electrical.ocv,float(increment[index]),state.ocv_roundoff)
        result=replace(result,electrical=replace(result.electrical,ocv=float(value)),ocv_roundoff=float(correction))
    evaluate(model,result,inputs,selected=state.modes,_stage=True)
    return result


def project(model,state,indices): return mechanical.project(model,state,indices)


def step(model,state,dt,inputs=None,event_tolerance=1e-10,*,_localization_probe=False):
    c=model.circuit
    finite(dt,'powered timestep',positive=True)
    if isinstance(inputs,Command) and (inputs.localization_probe or inputs.inventory_probe) and not _localization_probe: raise EnergyError('localization probe is not a public accepted trajectory')
    frequency=np.sqrt(model.gear.stiffness*(1/(model.gear.ratio**2*model.gear.motor_inertia)+1/model.gear.output_inertia))
    thermal_times=[capacity/conductance for capacity,conductance in ((model.gear.motor_capacity,model.gear.motor_conductance),(model.gear.gear_capacity,model.gear.gear_conductance)) if conductance>0]
    electrical_time=min(c.inductance/(motor_resistance(model,state)+c.esc_resistance+c.snubber_resistance),c.bus_capacity*c.battery_resistance)
    if model.adaptive is None and (dt>min([electrical_time,*thermal_times])/10 or dt*frequency>.05):
        raise EnergyError('unresolved powered electrical/gear timescale')
    result=mechanical.step(model,state,dt,inputs,event_tolerance,kernel=sys.modules[__name__])
    validate(model,result)
    if model.adaptive is None and dt>c.inductance/(motor_resistance(model,result)+c.esc_resistance+c.snubber_resistance)/10:
        raise EnergyError('unresolved temperature-adjusted electrical timescale')
    return result


def sources():
    result=mechanical.sources()
    for name in ('r13_powered_material.py','r13_adaptive_trial.py','r13_electrical_port.py','r08_circuit.py','r07_motor_gear.py'):
        result['files'][name]=hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
    return result


def snapshot(model,state):
    validate(model,state)
    raw={'version':1,'configuration':mechanical.world_hybrid.restart.digest(asdict(model)),
         'sources':sources(),'state':asdict(state)}
    return {**raw,'integrity':mechanical.world_hybrid.restart.digest(raw)}


def restore(model,payload):
    if not isinstance(payload,dict) or set(payload)!={'version','configuration','sources','state','integrity'}: raise EnergyError('invalid powered snapshot envelope')
    raw={k:v for k,v in payload.items() if k!='integrity'}
    try: digest=mechanical.world_hybrid.restart.digest(raw)
    except (TypeError,ValueError) as exc: raise EnergyError('invalid powered snapshot encoding') from exc
    if payload['version']!=1 or payload['integrity']!=digest or payload['sources']!=sources() or payload['configuration']!=mechanical.world_hybrid.restart.digest(asdict(model)):
        raise EnergyError('powered snapshot configuration/source/integrity mismatch')
    try:
        data=dict(payload['state']); material=dict(data.pop('material')); material['q']=tuple(material['q']); material['v']=tuple(material['v'])
        lower={k:tuple(v) for k,v in data.pop('lower').items()}; electric=electrical.State(**data.pop('electrical'))
        for key in ('rotor_angles','rotor_speeds'): data[key]=tuple(data[key])
        if data.get('limiter_trip_bracket') is not None: data['limiter_trip_bracket']=tuple(data['limiter_trip_bracket'])
        data['modes']=None if data['modes'] is None else tuple(data['modes'])
        data['events']=tuple({**x,'before':tuple(x['before']),'after':tuple(x['after'])} for x in data['events'])
        result=State(mechanical.world.State(**material),mechanical.physical.LowerState(**lower),electrical=electric,**data)
        validate(model,result)
    except (TypeError,ValueError,KeyError) as exc: raise EnergyError('invalid powered snapshot state') from exc
    return result
