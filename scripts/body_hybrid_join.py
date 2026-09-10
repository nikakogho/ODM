"""Event-bracketed friction for the actual-current articulated-person join."""
from dataclasses import dataclass,replace
import numpy as np
from scripts import body_drive_join as drive,body_winding_join as body,reduced_coulomb as reduced
from experiments import variational_ports as ports
from simulation.src.odm_sim import r13_coulomb_modes as modes


@dataclass(frozen=True)
class State:
    drive: drive.State
    modes: tuple | None = None
    projection_work: float = 0.
    events: tuple = ()


class Transition(Exception):
    def __init__(self,reason,indices=()):self.reason=reason;self.indices=tuple(indices)


def incidence(m,q):
    mm=m.mechanical.mechanical;g=np.zeros((m.mechanical.size,2))
    for i,kind in enumerate(('clutch','brake')):g[:mm.size,i]=ports.incidence(mm,np.asarray(q[:mm.size]),kind)
    return g


def system(m,s):
    mm=m.mechanical.mechanical;n=mm.size;q=np.array(s.q);v=np.array(s.v);g=m.electrical.gear;c=g.circuit
    mesh=g.mesh_stiffness*(q[n-2]/g.ratio-q[n-1])+g.mesh_damping*(v[n-2]/g.ratio-v[n-1]);force=np.zeros(m.mechanical.size)
    force[n-2]=c.kt*s.circuit[0]-mesh/g.ratio-c.viscous*v[n-2];force[n-1]=mesh-g.output_viscous*v[n-1]
    row=body.evaluate(m.mechanical,q,v,force);matrix=row['mass'];columns=incidence(m,q);radius=ports.radius(mm,q[6]);alpha=mm.diameter**2/(4*mm.width*mm.packing)
    target=alpha*v[6]**2/(2*radius**3)*np.array((1.,-1.))
    return matrix,columns,row['acceleration'],target


def select(m,s,caps,known_zero=(),exclude=()):
    matrix,g,acc,target=system(m,s)
    return reduced.choose(matrix,g,np.array(s.v),acc,target,caps,known_zero,exclude)['modes']


def check(m,s,caps,selected):
    matrix,g,acc,target=system(m,s);mobility,relative,free=reduced.system(matrix,g,np.array(s.v),acc,target)
    row=modes.fixed_mode(mobility,free,np.eye(2),np.ones(2),np.zeros((2,2)),np.array(caps),np.array(caps),np.zeros(2),selected)
    if row is None:raise Transition('capacity')
    tolerance=64*np.finfo(float).eps*np.sum(abs(g),axis=0)*max(np.max(abs(np.asarray(s.v))),1e-30)
    reversed_ports=[i for i,mode in enumerate(selected) if mode in (-1,1) and mode*relative[i]<-tolerance[i]]
    if reversed_ports:raise Transition('zero_slip',reversed_ports)


def trial(m,s,dt,caps,request,isolated,event_probe=False):
    selected=s.modes;static=[i for i,x in enumerate(selected) if x==0];mode='both' if len(static)==2 else 'clutch' if static==[0] else 'brake' if static==[1] else 'free'
    def friction(q,v):
        g=incidence(m,q);force=np.zeros(m.mechanical.size);heat=np.zeros(2);relative=g.T@v
        tolerance=64*np.finfo(float).eps*np.sum(abs(g),axis=0)*max(np.max(abs(v)),1e-30)
        for i,x in enumerate(selected):
            if x not in (-1,1):continue
            if x*relative[i]<-tolerance[i]:raise Transition('zero_slip',(i,))
            force-=g[:,i]*x*caps[i];heat[i]=caps[i]*max(0.,x*relative[i])
        return force,heat
    try:end=drive.step(m,replace(s.drive,mode=mode),dt,request,isolated,*caps,friction=friction,_event_probe=event_probe)
    except drive.d.CapacityTransition:raise Transition('capacity')
    if not event_probe:check(m,end,caps,selected)
    return replace(s,drive=end)


def project(m,s,indices):
    if not indices:return s
    matrix=body.evaluate(m.mechanical,s.drive.q,s.drive.v)['mass'];v=np.array(s.drive.v);g=incidence(m,s.drive.q)[:,indices];response=np.linalg.solve(matrix,g);before=.5*v@matrix@v
    v-=response@np.linalg.solve(g.T@response,g.T@v);work=float(.5*v@matrix@v-before)
    return replace(s,drive=replace(s.drive,v=tuple(map(float,v))),projection_work=s.projection_work+work)


def accounted(m,s):return drive.accounted(m,s.drive)-s.projection_work


def step(m,s,dt,clutch_capacity=0.,brake_capacity=0.,request=0.,isolated=None,event_tolerance=1e-10):
    drive.validate(m,s.drive)
    for x in (dt,event_tolerance):
        if type(x) not in (int,float) or not np.isfinite(x) or x<=0:raise ValueError('Positive finite interval and event tolerance')
    caps=(clutch_capacity,brake_capacity)
    if not np.all(np.isfinite(caps)) or min(caps)<0:raise ValueError('Nonnegative capacities')
    end=s.drive.time+dt;zeros=() if s.modes is None else tuple(i for i,x in enumerate(s.modes) if x==0);chosen=select(m,s.drive,caps,zeros)
    if s.modes is not None and chosen!=s.modes:s=replace(s,events=(*s.events,dict(time=s.drive.time,bracket_end=s.drive.time,reason='interval_reselection',before=s.modes,after=chosen)))
    s=replace(s,modes=chosen)
    for _ in range(32):
        remaining=min(dt,end-s.drive.time)
        if remaining<=0:return s
        try:return trial(m,s,remaining,caps,request,isolated)
        except Transition as failure:
            low=0.;high=remaining;accepted=s;last=failure
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5):break
                mid=(low+high)/2
                try:accepted=trial(m,s,mid,caps,request,isolated);low=mid
                except Transition as found:high=mid;last=found
            old=s.modes;zero={i for i,x in enumerate(old) if x==0}
            if last.reason=='zero_slip':zero.update(last.indices)
            if last.reason=='capacity':accepted=trial(m,accepted,high-low,caps,request,isolated,True)
            accepted=project(m,accepted,tuple(sorted(zero)));selected=select(m,accepted.drive,caps,tuple(sorted(zero)),(old,) if last.reason=='capacity' else ())
            if selected==old and low<=event_tolerance:raise RuntimeError('Unresolved zero-time transition')
            event=dict(time=accepted.drive.time,bracket_start=s.drive.time+low,bracket_end=s.drive.time+high,reason=last.reason,before=old,after=selected)
            s=replace(accepted,modes=selected,events=(*s.events,event))
    raise RuntimeError('Articulated hybrid event budget exhausted')
