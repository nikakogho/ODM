"""Common-stage twin mechanical / single battery-bus reference.

No clutch, brake, receiver, harness or electrical thermal qualification here.
"""
from dataclasses import dataclass,replace
import numpy as np
from scripts import twin_winding as twin
from simulation.src.odm_sim import r14_electrical_transfer as electrical


@dataclass(frozen=True)
class Model:
    mechanical: twin.Model
    drives: tuple
    environment: object = None

    def __post_init__(self):
        from scripts.twin_environment import Environment
        if self.environment is not None and (not isinstance(self.environment,Environment) or self.environment.mechanical!=self.mechanical):raise ValueError('Matching twin environment required')
        if not isinstance(self.drives,tuple) or len(self.drives)!=2 or not all(isinstance(d,electrical.Model) for d in self.drives):raise ValueError('Two explicit drives required')
        first=self.drives[0].gear.circuit
        shared=('bus_capacity','chemical_capacity','battery_resistance','empty_voltage','full_voltage','maximum_bus_voltage','dump_voltage','dump_resistance','charge_limit','discharge_limit')
        for drive in self.drives:
            c=drive.gear.circuit
            if any(getattr(c,k)!=getattr(first,k) for k in shared):raise ValueError('One physical shared battery and bus specification required')
            if c.inertia!=self.mechanical.mechanical.motor_axial_inertia or drive.gear.output_inertia!=self.mechanical.mechanical.gear_axial_inertia:raise ValueError('Rotor inertia ownership mismatch')


@dataclass(frozen=True)
class State:
    q: tuple
    v: tuple
    # i0, i1, shared V/OCV; five heat ledgers per drive; battery and dump heat.
    circuit: tuple
    time: float = 0.
    bms_open: bool = False
    isolated: bool = False
    modes: tuple = ('free','free')
    environment_heat: float = 0.
    friction_heat: tuple = (0.,0.,0.,0.)


class CapacityTransition(ValueError):pass


def initial(m,*,modes=('free','free'),**kwargs):
    q,v=twin.initial(m.mechanical,**kwargs)
    return State(tuple(map(float,q)),tuple(map(float,v)),(0.,0.,50.,50.)+(0.,)*12,modes=modes)


def validate(m,s):
    if not isinstance(s.friction_heat,tuple) or len(s.friction_heat)!=4 or not np.all(np.isfinite(s.friction_heat)) or min(s.friction_heat)<0:raise ValueError('Four nonnegative friction heat ledgers')
    if type(s.environment_heat) not in (int,float) or not np.isfinite(s.environment_heat) or s.environment_heat<0:raise ValueError('Finite nonnegative environmental heat')
    n=m.mechanical.size;c=m.drives[0].gear.circuit
    if np.shape(s.q)!=(n,) or np.shape(s.v)!=(n,) or not np.all(np.isfinite((*s.q,*s.v,*s.circuit))):raise ValueError('Complete finite twin state')
    for i in (0,1):
        index=m.mechanical.indices(i);twin.w.validate(m.mechanical.component(i),np.asarray(s.q)[index],np.asarray(s.v)[index])
    if len(s.circuit)!=16 or min(s.circuit[4:])<0:raise ValueError('Complete nonnegative heat ledgers')
    if type(s.bms_open) is not bool or type(s.isolated) is not bool or type(s.time) not in (int,float) or s.time<0 or not np.isfinite(s.time):raise ValueError('Typed topology and time')
    if not 0<s.circuit[2]<c.maximum_bus_voltage or not c.empty_voltage<=s.circuit[3]<=c.full_voltage:raise ValueError('Shared electrical domain exceeded')
    if not isinstance(s.modes,tuple) or len(s.modes)!=2 or any(mode not in ('free','clutch','brake','both') for mode in s.modes):raise ValueError('Two explicit static port modes')


def rhs(m,q,v,values,requests,isolated,opened,dump,friction=None):
    f=np.zeros(m.mechanical.size);dc=np.zeros(16);bus,ocv=values[2:4];shared=m.drives[0].gear.circuit
    if not 0<bus<shared.maximum_bus_voltage or not shared.empty_voltage<=ocv<=shared.full_voltage:raise ValueError('Electrical stage outside physical voltage domain')
    ib=(ocv-bus)/shared.battery_resistance if not isolated and not opened else 0.
    bus_draw=0.;mesh_power=0.
    for i,drive in enumerate(m.drives):
        index=m.mechanical.indices(i);g=drive.gear;c=g.circuit;wm,wo=v[index[-2:]];delta=q[index[-2]]/g.ratio-q[index[-1]];rate=wm/g.ratio-wo
        mm=m.mechanical.mechanical;length=q[index[6]];radius=np.sqrt(mm.core_radius**2+mm.diameter**2*(mm.total_length-length)/(4*mm.width*mm.packing))
        current=values[i];mesh=g.mesh_stiffness*delta+g.mesh_damping*rate
        demand=np.clip(requests[i]*radius/(g.ratio*c.kt),-drive.current_limit,drive.current_limit)
        duty=np.clip((c.kt*wm+(c.motor_resistance+c.esc_resistance)*demand+drive.current_gain*(demand-current))/bus,-1.,1.)
        resistance=c.snubber_resistance if isolated else c.esc_resistance
        dc[i]=((0. if isolated else duty*bus)-(c.motor_resistance+resistance)*current-c.kt*wm)/c.inductance
        bus_draw+=0. if isolated else duty*current
        f[index[-2]]+=c.kt*current-mesh/g.ratio-c.viscous*wm;f[index[-1]]+=mesh-g.output_viscous*wo
        start=4+5*i
        dc[start:start+5]=(c.motor_resistance*current**2+c.viscous*wm**2,0. if isolated else c.esc_resistance*current**2,c.snubber_resistance*current**2 if isolated else 0.,g.mesh_damping*rate**2,g.output_viscous*wo**2)
        mesh_power+=g.mesh_stiffness*delta*rate
    dc[2]=(ib-bus_draw-(bus/shared.dump_resistance if dump else 0.))/shared.bus_capacity;dc[3]=-ib/shared.chemical_capacity
    dc[14]=shared.battery_resistance*ib**2;dc[15]=bus**2/shared.dump_resistance if dump else 0.
    balance=float(f@v+mesh_power+sum(m.drives[i].gear.circuit.inductance*values[i]*dc[i] for i in (0,1))+shared.bus_capacity*bus*dc[2]+shared.chemical_capacity*ocv*dc[3]+sum(dc[4:]))
    heat=0.
    if m.environment is not None:
        extra,heat,_=m.environment.evaluate(q,v);f+=extra
    friction_heat=np.zeros(4)
    if friction is not None:
        extra,friction_heat=friction(q,v);extra=np.asarray(extra);friction_heat=np.asarray(friction_heat)
        if extra.shape!=f.shape or friction_heat.shape!=(4,) or not np.all(np.isfinite((*extra,*friction_heat))) or min(friction_heat)<0:raise ValueError('Physical twin friction force and heat required')
        if abs(float(extra@v)+sum(friction_heat))>1e-8:raise ValueError('Twin friction power mismatch')
        f+=extra
    mechanics=twin.evaluate(m.mechanical,q,v,f);acc=mechanics['acceleration']
    return np.concatenate((v,acc,dc)),dict(battery_current=ib,bus_draw=bus_draw,power_residual=balance,acceleration=acc,mass=mechanics['mass'],environment_heat_rate=heat,friction_heat_rate=friction_heat)


def accounted(m,s):
    q=np.array(s.q);v=np.array(s.v);c=m.drives[0].gear.circuit;value=float(.5*v@twin.mass(m.mechanical,q)@v+twin.potential(m.mechanical,q))
    for i,drive in enumerate(m.drives):
        index=m.mechanical.indices(i);delta=q[index[-2]]/drive.gear.ratio-q[index[-1]]
        value+=.5*drive.gear.mesh_stiffness*delta**2+.5*drive.gear.circuit.inductance*s.circuit[i]**2
    value+=.5*c.bus_capacity*s.circuit[2]**2+.5*c.chemical_capacity*(s.circuit[3]**2-c.empty_voltage**2)+sum(s.circuit[4:])
    if m.environment is not None:value+=m.environment.potential(q)
    return float(value+s.environment_heat+sum(s.friction_heat))


def step(m,s,dt,requests=(0.,0.),isolated=None,clutch_capacities=(10.,10.),brake_capacities=(10.,10.),friction=None,_event_probe=False):
    validate(m,s);isolated=s.isolated if isolated is None else isolated
    if type(isolated) is not bool or len(requests)!=2 or not np.all(np.isfinite(requests)):raise ValueError('Two finite commands and isolation required')
    if type(dt) not in (int,float) or not np.isfinite(dt) or not 0<dt<=min(d.transfer.dt for d in m.drives):raise ValueError('Bounded finite timestep')
    for capacities in (clutch_capacities,brake_capacities):
        if len(capacities)!=2 or not np.all(np.isfinite(capacities)) or min(capacities)<0:raise ValueError('Two finite nonnegative capacities')
    for i in (0,1):
        index=m.mechanical.indices(i);mm=m.mechanical.mechanical
        if dt>.05*s.q[index[6]]/mm.cells/(np.sqrt(mm.ea/mm.density)+abs(s.v[index[6]])):raise ValueError('Unresolved twin electrical step')
    c=m.drives[0].gear.circuit;ib=(s.circuit[3]-s.circuit[2])/c.battery_resistance if not isolated and not s.bms_open else 0.
    opened=s.bms_open or ib>c.discharge_limit or ib<-c.charge_limit;dump=s.circuit[2]>=c.dump_voltage;full=m.mechanical.size
    from scripts.twin_static_ports import Sticking
    locked=Sticking(m.mechanical,s.q,s.v,s.modes);n=len(locked.q)
    def f(y):
        q=locked.expand(y[:n]);v=locked.mapping(y[:n])@y[n:2*n];whole,row=rhs(m,q,v,y[2*n:2*n+16],requests,isolated,opened,dump,friction)
        acc,reactions=locked.response(y[:n],y[n:2*n],row['acceleration'],row['mass'])
        for (i,kind),load in reactions.items():
            capacity=(clutch_capacities if kind=='clutch' else brake_capacities)[i]
            if not _event_probe and abs(load)>capacity+1e-10:raise CapacityTransition('Twin static capacity exceeded; dynamic slip required')
        return np.concatenate((y[n:2*n],acc,whole[2*full:],(row['environment_heat_rate'],),row['friction_heat_rate']))
    y=np.array((*locked.q,*locked.v,*s.circuit,s.environment_heat,*s.friction_heat));a=f(y);b=f(y+dt*a/2);cc=f(y+dt*b/2);dd=f(y+dt*cc);end=y+dt*(a+2*b+2*cc+dd)/6
    q=locked.expand(end[:n]);v=locked.mapping(end[:n])@end[n:2*n]
    result=State(tuple(map(float,q)),tuple(map(float,v)),tuple(map(float,end[2*n:2*n+16])),s.time+dt,opened,isolated,s.modes,float(end[-5]),tuple(map(float,end[-4:])));validate(m,result);return result
