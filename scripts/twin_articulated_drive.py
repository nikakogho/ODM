"""Shared two-current circuit plus articulated twin mechanics at every RK stage."""
from dataclasses import dataclass,replace
import numpy as np
from scripts import twin_articulated as body,two_drive_circuit as electrical,twin_static_ports as ports

State=electrical.State
CapacityTransition=electrical.CapacityTransition


@dataclass(frozen=True)
class Model:
    mechanical: body.Model
    drives: tuple

    def __post_init__(self):
        if not isinstance(self.mechanical,body.Model):raise ValueError('Explicit articulated twin mechanics')
        self.circuit_model()

    def circuit_model(self):return electrical.Model(self.mechanical.cable,self.drives,self.mechanical.cable_environment)


def initial(m,modes=('free','free'),**kwargs):
    q,v=body.initial(m.mechanical,**kwargs);return State(tuple(map(float,q)),tuple(map(float,v)),(0.,0.,50.,50.)+(0.,)*12,modes=modes)


def cable_state(m,s):
    n=m.mechanical.cable.size;return replace(s,q=tuple(s.q[:n]),v=tuple(s.v[:n]))


def validate(m,s):
    body.validate(m.mechanical,s.q,s.v);electrical.validate(m.circuit_model(),cable_state(m,s))


def rhs(m,q,v,values,requests,isolated,opened,dump,friction=None):
    n=m.mechanical.cable.size
    # Existing twin circuit and cable equations own both rotor forces once.
    rates,row=electrical.rhs(m.circuit_model(),q[:n],v[:n],values,requests,isolated,opened,dump,friction)
    force,heat,_=body.harness_loads(m.mechanical,q,v);person=body.harness.person_evaluate(m.mechanical.harness_model(),q[n:],v[n:],force[n:]);acc=np.concatenate((row['acceleration']+np.linalg.solve(row['mass'],force[:n]),person['acceleration']));matrix=np.zeros((len(q),len(q)));matrix[:n,:n]=row['mass'];matrix[n:,n:]=person['mass']
    return acc,rates[2*n:],dict(mass=matrix,environment_heat_rate=row['environment_heat_rate']+heat+person['heat_rate'],friction_heat_rate=row['friction_heat_rate'])


def accounted(m,s):
    n=m.mechanical.cable.size;q=np.asarray(s.q);v=np.asarray(s.v);person=body.harness.person_evaluate(m.mechanical.harness_model(),q[n:],v[n:]);potential=body.harness_loads(m.mechanical,q,v)[2]
    return electrical.accounted(m.circuit_model(),cable_state(m,s))+person['energy']+potential


def step(m,s,dt,requests=(0.,0.),isolated=None,clutch_capacities=(10.,10.),brake_capacities=(10.,10.),friction=None,_event_probe=False):
    validate(m,s);isolated=s.isolated if isolated is None else isolated
    if type(isolated) is not bool or len(requests)!=2 or not np.all(np.isfinite(requests)):raise ValueError('Two finite commands and typed isolation')
    if type(dt) not in (int,float) or not np.isfinite(dt) or not 0<dt<=min(d.transfer.dt for d in m.drives):raise ValueError('Bounded finite electrical step')
    for caps in (clutch_capacities,brake_capacities):
        if len(caps)!=2 or not np.all(np.isfinite(caps)) or min(caps)<0:raise ValueError('Two finite nonnegative capacities')
    mm=m.mechanical.cable;n=mm.size;nperson=m.mechanical.person.size
    for i in (0,1):
        index=mm.indices(i);local=mm.component(i)
        if dt>.05*s.q[index[6]]/local.cells/(np.sqrt(local.ea/local.density)+abs(s.v[index[6]])):raise ValueError('Unresolved articulated twin cable step')
    c=m.drives[0].gear.circuit;ib=(s.circuit[3]-s.circuit[2])/c.battery_resistance if not isolated and not s.bms_open else 0.;opened=s.bms_open or ib>c.discharge_limit or ib<-c.charge_limit;dump=s.circuit[2]>=c.dump_voltage;locked=ports.Sticking(mm,s.q[:n],s.v[:n],s.modes);k=len(locked.q);nr=k+nperson
    def expand(z,u):return np.concatenate((locked.expand(z[:k]),z[k:])),np.concatenate((locked.mapping(z[:k])@u[:k],u[k:]))
    def f(y):
        z,u=y[:nr],y[nr:2*nr];q,v=expand(z,u);acc,dc,row=rhs(m,q,v,y[2*nr:2*nr+16],requests,isolated,opened,dump,friction);reduced,reactions=locked.response(z[:k],u[:k],acc[:n],row['mass'][:n,:n])
        for (i,kind),load in reactions.items():
            cap=(clutch_capacities if kind=='clutch' else brake_capacities)[i]
            if not _event_probe and abs(load)>cap+1e-10:raise CapacityTransition('Articulated twin static capacity exceeded')
        return np.concatenate((u,reduced,acc[n:],dc,(row['environment_heat_rate'],),row['friction_heat_rate']))
    y=np.concatenate((locked.q,s.q[n:],locked.v,s.v[n:],s.circuit,(s.environment_heat,),s.friction_heat));a=f(y);b=f(y+dt*a/2);c=f(y+dt*b/2);d=f(y+dt*c);end=y+dt*(a+2*b+2*c+d)/6;q,v=expand(end[:nr],end[nr:2*nr]);result=State(tuple(map(float,q)),tuple(map(float,v)),tuple(map(float,end[2*nr:2*nr+16])),s.time+dt,opened,isolated,s.modes,float(end[-5]),tuple(map(float,end[-4:])));validate(m,result);return result
