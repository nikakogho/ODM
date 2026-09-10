"""Actual-current circuit driving cable/chassis and articulated-person straps.

One RK stage owns every coordinate and force. Static clutch/brake modes reject
capacity loss; this module does not silently keep an overloaded port locked.
"""
from dataclasses import dataclass,replace
import numpy as np
from scripts import body_winding_join as body
from experiments import variational_electrical as d,variational_ports as ports


@dataclass(frozen=True)
class Model:
    mechanical: body.Model
    electrical: d.electrical.Model

    def __post_init__(self):
        if not isinstance(self.mechanical,body.Model):raise ValueError('Explicit articulated/cable model')
        d.Model(self.mechanical.mechanical,self.electrical)


@dataclass(frozen=True)
class State:
    q: tuple
    v: tuple
    circuit: tuple
    time: float = 0.
    bms_open: bool = False
    isolated: bool = False
    mode: str = 'free'
    environment_heat: float = 0.
    clutch_heat: float = 0.
    brake_heat: float = 0.


def initial(m,mode='free',**kwargs):
    q,v=body.initial(m.mechanical,**kwargs);s=State(tuple(map(float,q)),tuple(map(float,v)),(0.,50.,50.)+(0.,)*7,mode=mode);validate(m,s);return s


def local(m,s):
    n=m.mechanical.mechanical.size
    return d.State(s.q[:n],s.v[:n],s.circuit,s.time,s.bms_open,s.isolated,s.mode,s.clutch_heat,s.brake_heat,s.environment_heat)


def validate(m,s):
    if not isinstance(s,State):raise ValueError('Complete joined state')
    body.validate(m.mechanical,s.q,s.v);d.validate(d.Model(m.mechanical.mechanical,m.electrical),local(m,s))


def accounted(m,s):
    validate(m,s);n=m.mechanical.mechanical.size;q=np.asarray(s.q);v=np.asarray(s.v)
    cable=d.accounted(d.Model(m.mechanical.mechanical,m.electrical),local(m,s))
    person=body.person_evaluate(m.mechanical,q[n:],v[n:])
    return cable+person['energy']+body.environment(m.mechanical,q,v)[2]


class FreeCoordinates:
    def __init__(self,m,q,v):self.model=m;self.q=np.asarray(q);self.v=np.asarray(v)
    def expand(self,q):return q
    def mapping(self,q):return np.eye(self.model.size)
    def response(self,q,v,force,backend):
        if backend=='reference':return body.w.evaluate(self.model,q,v,force)['acceleration'],{}
        from experiments import variational_compiled as compiled
        return compiled.evaluate_raw(compiled.parameters(self.model),q,v,force)[0],{}


def step(m,s,dt,request=0.,isolated=None,clutch_capacity=10.,brake_capacity=10.,friction=None,_event_probe=False):
    validate(m,s);isolated=s.isolated if isolated is None else isolated
    if type(isolated) is not bool or not np.isfinite(request):raise ValueError('Finite request and explicit isolation')
    for value in (clutch_capacity,brake_capacity):
        if type(value) not in (int,float) or not np.isfinite(value) or value<0:raise ValueError('Finite nonnegative capacity')
    mm=m.mechanical.mechanical;nc=mm.size;nb=m.mechanical.person.size
    if type(dt) not in (int,float) or not np.isfinite(dt) or not 0<dt<=m.electrical.transfer.dt:raise ValueError('Bounded timestep')
    if dt>.05*s.q[6]/mm.cells/(np.sqrt(mm.ea/mm.density)+abs(s.v[6])):raise ValueError('Unresolved cable step')
    dm=d.Model(mm,m.electrical);ls=local(m,s);old=tuple(map(float,d.legacy(dm,ls)));port,opened=d.electrical.electrical_port(m.electrical,old,isolated=isolated,bms_open=s.bms_open)
    locked=FreeCoordinates(mm,s.q[:nc],s.v[:nc]) if s.mode=='free' else ports.Sticking(mm,np.asarray(s.q[:nc]),np.asarray(s.v[:nc]),clutch=s.mode in ('clutch','both'),brake=s.mode in ('brake','both'))
    nr=len(locked.q);size=nr+nb
    def rhs(y):
        z=y[:size];u=y[size:2*size];circuit=y[2*size:2*size+10]
        cq=locked.expand(z[:nr]);cv=locked.mapping(z[:nr])@u[:nr];q=np.concatenate((cq,z[nr:]));v=np.concatenate((cv,u[nr:]))
        radius=float(ports.radius(mm,cq[6]));legacy=d.legacy(dm,ls,cq,cv,circuit);output,de=port(legacy,float(cv[-1]*radius),radius,float(request));gear=m.electrical.gear;c=gear.circuit
        mesh=gear.mesh_stiffness*legacy[2]+gear.mesh_damping*(cv[-2]/gear.ratio-cv[-1]);sf,heat,*_=body.environment(m.mechanical,q,v)
        losses=(0.,0.)
        if friction is not None:
            extra,losses=friction(q,v)
            if np.shape(extra)!=(m.mechanical.size,) or not np.all(np.isfinite(extra)) or len(losses)!=2 or not np.all(np.isfinite(losses)) or min(losses)<0:raise ValueError('Passive complete friction force/heat required')
            sf+=extra
        f=sf[:nc].copy();f[-2]+=c.kt*circuit[0]-mesh/gear.ratio-c.viscous*cv[-2];f[-1]+=output*radius
        acc,reactions=locked.response(z[:nr],u[:nr],f,m.mechanical.backend)
        for kind,value in reactions.items():
            if not _event_probe and abs(value)>(clutch_capacity if kind=='clutch' else brake_capacity)+1e-10:raise d.CapacityTransition(kind)
        person=body.person_evaluate(m.mechanical,q[nc:],v[nc:],sf[nc:]);dc=np.array((de[0],de[3],de[4],*de[5:12]))
        return np.concatenate((u,acc,person['acceleration'],dc,(heat+person['heat_rate'],*losses)))
    y=np.concatenate((locked.q,s.q[nc:],locked.v,s.v[nc:],s.circuit,(s.environment_heat,s.clutch_heat,s.brake_heat)))
    a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);f=rhs(y+dt*c);end=y+dt*(a+2*b+2*c+f)/6
    q=np.concatenate((locked.expand(end[:nr]),end[nr:size]));v=np.concatenate((locked.mapping(end[:nr])@end[size:size+nr],end[size+nr:2*size]))
    result=State(tuple(map(float,q)),tuple(map(float,v)),tuple(map(float,end[2*size:2*size+10])),s.time+dt,opened,isolated,s.mode,*map(float,end[-3:]));validate(m,result);return result
