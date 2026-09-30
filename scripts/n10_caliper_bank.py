"""Supported independent caliper bank for the common finite electrical bus.

No battery/capacitor state is present here. The common circuit owns pilot
power supply. Housing support is mandatory until moving gas/mass is joined.
"""
from dataclasses import dataclass,field
import math
import numpy as np
from scripts import n10_regulated_supply as supply,n10_valves as valves,n10_relief_port as relief_port,n10_gas_wall as wall_port
from scripts import n10_caliper_body_heat as body_port


@dataclass(frozen=True)
class Parameters:
    supply:supply.Parameters=field(default_factory=supply.Parameters)
    valves:valves.Parameters=field(default_factory=valves.Parameters)
    active_calipers:tuple=(0,1)
    friction_coefficient:float=.45
    braking_radius_m:float=.079502
    maximum_gauge_pressure_Pa:float=100*6894.757293
    minimum_release_gauge_pressure_Pa:float=85*6894.757293
    piston_axes_local:tuple=((0.,1.,0.),)*4
    relief:relief_port.Parameters | None = None
    walls:wall_port.Parameters | None = None
    bodies:body_port.Parameters | None = None

    def __post_init__(self):
        if not isinstance(self.supply,supply.Parameters) or not isinstance(self.valves,valves.Parameters):raise ValueError('Owned supported air and valve bank required')
        if self.relief is not None and not isinstance(self.relief,relief_port.Parameters):raise ValueError('Explicit owned relief parameters required')
        if self.walls is not None and (not isinstance(self.walls,wall_port.Parameters) or self.supply.tank_conductance!=0 or self.supply.manifold_conductance!=0):raise ValueError('Finite walls replace tank/manifold ambient heat paths')
        if self.supply.caliper.piston_gravity!=0:raise ValueError('Bank owns per-caliper axial gravity')
        k=self.supply.count
        if self.bodies is not None and (not isinstance(self.bodies,body_port.Parameters) or self.bodies.count!=k):raise ValueError('One finite thermal body per caliper required')
        if not isinstance(self.active_calipers,tuple) or not self.active_calipers or len(set(self.active_calipers))!=len(self.active_calipers) or any(type(i) is not int or not 0<=i<k for i in self.active_calipers):raise ValueError('Explicit unique active-disc caliper indices required')
        axes=np.asarray(self.piston_axes_local)
        if not isinstance(self.piston_axes_local,tuple) or axes.shape!=(k,3) or not np.all(np.isfinite(axes)) or max(abs(np.linalg.norm(axes,axis=1)-1))>1e-12:raise ValueError('One unit mounted axis per caliper required')
        if not math.isfinite(self.friction_coefficient) or not 0<=self.friction_coefficient<=1 or not math.isfinite(self.braking_radius_m) or self.braking_radius_m<=0:raise ValueError('Physical disc geometry/friction required')
        if not math.isfinite(self.maximum_gauge_pressure_Pa) or self.maximum_gauge_pressure_Pa<=0:raise ValueError('Positive declared pressure boundary required')
        if not math.isfinite(self.minimum_release_gauge_pressure_Pa) or not 0<self.minimum_release_gauge_pressure_Pa<self.maximum_gauge_pressure_Pa:raise ValueError('Ordered declared release and maximum pressures required')

    @property
    def air_size(self):return 6+8*self.supply.count
    @property
    def valve_end(self):return self.air_size+3*self.supply.count
    @property
    def wall_start(self):return self.valve_end+(3 if self.relief is not None else 0)

    @property
    def body_start(self):return self.wall_start+(3 if self.walls is not None else 0)

    @property
    def size(self):return self.body_start+(self.supply.count+1 if self.bodies is not None else 0)


def split(p,y):
    y=np.asarray(y,dtype=float)
    if y.shape!=(p.size,) or not np.all(np.isfinite(y)):raise ValueError('Complete owned bank state required')
    return y[:p.air_size],y[p.air_size:p.valve_end].reshape(p.supply.count,3)


def initial(p,gravity):
    y=supply.initial(p.supply);g=p.supply.caliper
    if np.shape(gravity)!=(p.supply.count,):raise ValueError('One axial gravity per caliper required')
    for i,acc in enumerate(gravity):
        j=5+8*i;x=(g.piston_mass*acc-g.spring_preload)/(g.spring_stiffness+g.pad_stiffness);volume=g.dead_volume+g.piston_area*x
        if volume<=0:raise ValueError('Positive initialized chamber volume required')
        y[j]=g.ambient_pressure*volume/(g.gas_constant*g.ambient_temperature);y[j+1]=g.ambient_pressure*volume/(g.gamma-1);y[j+2]=x
    return np.r_[y,np.tile([0.,1.,0.],p.supply.count),[0.,0.,0.] if p.relief is not None else [],[0.,0.,0.] if p.walls is not None else [],np.zeros(p.supply.count+1) if p.bodies is not None else []]


def evaluate(p,y,controls,bus,gravity,regulator_fault='healthy',relief_fault='healthy'):
    air,vs=split(p,y);rates,meta=supply.evaluate(p.supply,air,controls,regulator_fault);states=supply.chambers(p.supply,air)
    if np.shape(gravity)!=(p.supply.count,) or not np.all(np.isfinite(gravity)):raise ValueError('Finite mounted axial gravity required')
    vr=[];power=0.;calipers=[]
    for i,(state,control,vs_i,acc) in enumerate(zip(states,controls,vs,gravity)):
        rate,detail=valves.evaluate(p.valves,vs_i,control,float(bus));vr.extend(rate);power+=detail['pilot_power_W']
        ideal,_=supply.gas.evaluate(p.supply.caliper,state,control)
        finite,caliper=supply.gas.evaluate(p.supply.caliper,state,control,flow_fractions=detail['flow_fractions']);finite[5]+=acc
        delta=finite-ideal;rates[2:4]+=delta[:2];rates[5+8*i:13+8*i]+=delta[2:];calipers.append(caliper)
    meta.update(calipers=calipers,pilot_power_W=power,bus_current_A=power/bus)
    relief_rates=[]
    if p.relief is not None:
        relief_rates,detail=relief_port.evaluate(p.relief,p.supply.caliper,y[p.valve_end:p.wall_start],air[2],air[3],relief_fault)
        rates[2]+=detail['manifold_mass_rate_kg_s'];rates[3]+=detail['manifold_energy_rate_W'];meta.update(detail)
    elif relief_fault!='healthy':raise ValueError('Relief fault requires its physical owner')
    wall_rates=[]
    if p.walls is not None:
        g=p.supply.caliper
        wall_rates,heat,detail=wall_port.evaluate(p.walls,y[p.wall_start:p.body_start],np.array([air[1]/air[0],air[3]/air[2]])/g.cv,g.ambient_temperature)
        rates[1]+=heat[0];rates[3]+=heat[1];meta.update(detail)
    body_rates=[]
    if p.bodies is not None:
        g=p.supply.caliper;temperatures=[c['chamber_temperature_K'] for c in calipers]
        dissipation=[g.piston_damping*air[8+8*i]**2+supply.gas.contacts(g,air[7+8*i],air[8+8*i])[2] for i in range(p.supply.count)]
        body_rates,heat,detail=body_port.exchange(p.bodies,y[p.body_start:-1],temperatures,[g.chamber_conductance]*p.supply.count,dissipation,g.ambient_temperature)
        for i in range(p.supply.count):
            old_heat=g.chamber_conductance*(g.ambient_temperature-temperatures[i])
            rates[6+8*i]+=heat[i]-old_heat
            rates[12+8*i]+=old_heat-dissipation[i]
        meta.update(detail)
    return np.r_[rates,vr,relief_rates,wall_rates,body_rates],meta


def validate(p,y,controls):
    air,vs=split(p,y);supply.chambers(p.supply,air)
    if len(controls)!=p.supply.count or not all(isinstance(c,supply.gas.Control) for c in controls):raise ValueError('One explicit control per physical caliper required')
    for s in supply.chambers(p.supply,air):supply.gas.gas(p.supply.caliper,s)
    for s in vs:valves.validate(s)
    if p.walls is not None:
        g=p.supply.caliper
        wall_port.evaluate(p.walls,y[p.wall_start:p.body_start],np.array([air[1]/air[0],air[3]/air[2]])/g.cv,g.ambient_temperature)
    if p.bodies is not None:
        g=p.supply.caliper
        body_port.exchange(p.bodies,y[p.body_start:-1],[g.ambient_temperature]*p.supply.count,[0.]*p.supply.count,[0.]*p.supply.count,g.ambient_temperature)


def accounted(p,y,gravity):
    air,vs=split(p,y);g=p.supply.caliper
    return supply.accounted(p.supply,air)+sum(vs[:,2])-sum(g.piston_mass*acc*air[7+8*i] for i,acc in enumerate(gravity))+(y[p.valve_end+2] if p.relief is not None else 0.)+(sum(y[p.wall_start:p.body_start]) if p.walls is not None else 0.)+(sum(y[p.body_start:]) if p.bodies is not None else 0.)


def capacity(p,y):
    air,_=split(p,y);g=p.supply.caliper
    return p.friction_coefficient*p.braking_radius_m*sum(supply.gas.contacts(g,air[7+8*i],air[8+8*i])[0] for i in p.active_calipers)


def mass_accounted(p,y):return supply.mass_accounted(p.supply,split(p,y)[0])+(y[p.valve_end+1] if p.relief is not None else 0.)


def pressure_margins(p,y):
    """Caliper inlet AND individual chambers; excludes separately rated tank.

This is a stop boundary, not a relief law or a burst prediction. Checking only
chambers misses excessive inlet pressure when finite supply valves are shut.
"""
    air,_=split(p,y);g=p.supply.caliper
    values=[(g.gamma-1)*air[3]/g.reservoir_volume]
    values.extend(supply.gas.gas(g,s)[2] for s in supply.chambers(p.supply,air))
    return p.maximum_gauge_pressure_Pa-(np.asarray(values)-g.ambient_pressure)


def pilot_power(p,y,controls,bus):
    _,vs=split(p,y)
    if len(controls)!=p.supply.count:raise ValueError('Complete independent controls required')
    return sum(valves.evaluate(p.valves,s,c,float(bus))[1]['pilot_power_W'] for s,c in zip(vs,controls))


def ledgers(p):
    # Air: each chamber enthalpy, ambient work, heat; one shared heat export.
    return np.array([j for i in range(p.supply.count) for j in (10+8*i,11+8*i,12+8*i)]+[p.air_size-1]+[p.air_size+3*i+2 for i in range(p.supply.count)]+([p.valve_end+2] if p.relief is not None else [])+([p.wall_start+2] if p.walls is not None else [])+([p.size-1] if p.bodies is not None else []))


def positive_ledgers(p):
    """Indices in ledgers(p), not state indices; heat export can be signed."""
    return tuple(range(3*p.supply.count+1,4*p.supply.count+1+(1 if p.relief is not None else 0)))
