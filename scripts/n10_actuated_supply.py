"""Supported independent calipers with finite valve lag and one finite DC bus.

Reuses the existing valve/air/battery laws. Battery charging/BMS/contactor
events are not a new full electrical lifecycle here; connection is an explicit
topology input. No person, disc torque or moving-flow momentum is implied.
"""
from dataclasses import dataclass,field
import numpy as np
from scripts import n10_regulated_supply as supply,n10_valves as valves
from simulation.src.odm_sim import r14_electrical_transfer as electric
from simulation.src.odm_sim.r30_winding_inputs import reference


def circuit_default():return electric.from_inputs(reference()).gear.circuit


@dataclass(frozen=True)
class Parameters:
    supply:supply.Parameters=field(default_factory=supply.Parameters)
    valves:valves.Parameters=field(default_factory=valves.Parameters)
    circuit:object=field(default_factory=circuit_default)

    def __post_init__(self):
        if not isinstance(self.supply,supply.Parameters) or not isinstance(self.valves,valves.Parameters) or not isinstance(self.circuit,type(circuit_default())):raise ValueError('Explicit air, valve and finite circuit owners required')


def initial(p,voltage=50.):
    if not p.circuit.empty_voltage<voltage<p.circuit.full_voltage:raise ValueError('Interior initial battery voltage required')
    return np.r_[supply.initial(p.supply),np.tile([0.,1.,0.],p.supply.count),voltage,voltage,0.]


def split(p,y):
    n=6+8*p.supply.count;k=p.supply.count;y=np.asarray(y,dtype=float)
    if y.shape!=(n+3*k+3,) or not np.all(np.isfinite(y)) or min(y[-3:-1])<=0:raise ValueError('Complete positive finite-bus actuator state required')
    return y[:n],y[n:n+3*k].reshape(k,3),y[-3:]


def evaluate(p,y,controls,regulator_fault='healthy',connected=True):
    if type(connected) is not bool:raise ValueError('Explicit battery topology required')
    air,vs,dc=split(p,y);base,meta=supply.evaluate(p.supply,air,controls,regulator_fault);states=supply.chambers(p.supply,air)
    bus,ocv,_=dc;vr=[];powers=[];calipers=[]
    for i,(state,control,valve_state) in enumerate(zip(states,controls,vs)):
        rate,detail=valves.evaluate(p.valves,valve_state,control,float(bus));vr.extend(rate);powers.append(detail['pilot_power_W'])
        ideal,_=supply.gas.evaluate(p.supply.caliper,state,control)
        finite,caliper=supply.gas.evaluate(p.supply.caliper,state,control,flow_fractions=detail['flow_fractions'])
        delta=finite-ideal;base[2:4]+=delta[:2];base[5+8*i:13+8*i]+=delta[2:];calipers.append(caliper)
    current=(ocv-bus)/p.circuit.battery_resistance if connected else 0.;load=sum(powers)/bus
    dc_rate=[(current-load)/p.circuit.bus_capacity,-current/p.circuit.chemical_capacity,current*current*p.circuit.battery_resistance]
    meta.update(calipers=calipers,bus_V=bus,ocv_V=ocv,battery_current_A=current,pilot_power_W=sum(powers),valve_fractions=vs[:,:2].tolist())
    return np.r_[base,vr,dc_rate],meta


def accounted(p,y):
    air,vs,(bus,ocv,heat)=split(p,y);c=p.circuit
    return supply.accounted(p.supply,air)+sum(vs[:,2])+.5*c.bus_capacity*bus**2+.5*c.chemical_capacity*(ocv**2-c.empty_voltage**2)+heat


def mass_accounted(p,y):return supply.mass_accounted(p.supply,split(p,y)[0])
