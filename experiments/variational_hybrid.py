"""Event-bracketed clutch/brake lifecycle over the variational current join."""
from dataclasses import dataclass,replace
import numpy as np
from . import variational_electrical as drive,variational_ports as ports,variational_winding as mechanical
from simulation.src.odm_sim import r13_coulomb_modes as modes
from simulation.src.odm_sim.stage12a2_energy_ports import finite
from scripts.arrow_mass_solve import kernel as arrow_solve


@dataclass(frozen=True)
class State:
    drive: drive.State
    modes: tuple | None = None
    projection_work: float = 0.
    events: tuple = ()


class Transition(Exception):
    def __init__(self,reason,indices=()):self.reason=reason;self.indices=tuple(indices)


def system(m,s,environment=None,fixed=()):
    drive.supported_pneumatic(m,fixed)
    q=np.asarray(s.q);v=np.asarray(s.v);g=m.electrical.gear;c=g.circuit
    mesh=drive.mesh_port(m,q,v)['torque']
    f=np.zeros(m.mechanical.size);f[-2]=c.kt*s.circuit[0]-mesh/g.ratio-c.viscous*v[-2];f[-1]=mesh-g.output_viscous*v[-1]
    f+=drive.loss_ports(m,q,v)[0]
    if environment is not None:f+=environment(q,v)[0]
    if m.pneumatic_mount is not None:
        rate=drive.pneumatic_law.evaluate(drive.pneumatic_plant(m,q),s.pneumatic_state,s.pneumatic_control)[0]
        condensed,_,_=drive.piston_dynamics.reduced(m,q,v,f,s.pneumatic_state,rate)
        mass=condensed.mass;acc=np.linalg.solve(mass,condensed.load)
    elif m.numerical_backend=='compiled':
        from . import variational_compiled as compiled
        acc,mass=compiled.evaluate_raw(compiled.parameters(m.mechanical),q,v,f)
    else:
        row=mechanical.evaluate(m.mechanical,q,v,f);acc=row['acceleration'];mass=row['mass']
    incidence=np.column_stack([ports.incidence(m.mechanical,q,kind) for kind in ('clutch','brake')])
    r=ports.radius(m.mechanical,q[6]);alpha=mechanical.radius_alpha(m.mechanical)
    target=alpha/(2*r**3)*v[6]**2*np.array((1.,-1.))
    # Only two scalar friction ports act on this large mechanical system.
    # Their exact Schur mobility avoids full inverse/eigenvalue/least-squares
    # work at every mode check; the constrained drive still solves full motion.
    if fixed:
        ports.Sticking(m.mechanical,q,v,fixed=fixed)
        active=np.array([i for i in range(m.mechanical.size) if i not in fixed]);block=mass[np.ix_(active,active)]
        constrained=np.zeros_like(acc);constrained[active]=np.linalg.solve(block,(mass@acc)[active]);acc=constrained
        response=np.zeros_like(incidence);response[active]=np.linalg.solve(block,incidence[active])
    else:response=arrow_solve(mass,incidence,m.mechanical.cells) if m.mechanical.cells>=8 else np.linalg.solve(mass,incidence)
    mobility=incidence.T@response
    return mass,mobility,incidence,acc,target


def select(m,s,caps,known_zero=(),exclude=(),environment=None,fixed=()):
    caps=drive.capacity_limits(m,s.thermal_energy,caps,s.pneumatic_state,s.bank_state)
    mass,mobility,incidence,acc,target=system(m,s,environment,fixed)
    velocity=np.asarray(s.v);relative=incidence.T@velocity
    tolerance=64*np.finfo(float).eps*np.sum(abs(incidence),axis=0)*max(float(np.max(abs(velocity))),1e-30)
    relative=np.where(abs(relative)<=tolerance,0.,relative)
    row=modes.choose(mobility,relative,incidence.T@acc-target,np.eye(2),np.ones(2),np.zeros((2,2)),caps,caps,np.zeros(2),
                     known_zero=known_zero,exclude=exclude)
    return row['modes']


def fixed_check(m,s,caps,selected,environment=None,fixed=()):
    caps=drive.capacity_limits(m,s.thermal_energy,caps,s.pneumatic_state,s.bank_state)
    recovered=tuple(i for i,k in enumerate(selected) if k==2 and caps[i]>0)
    if recovered:raise Transition('capacity_activation',recovered)
    mass,mobility,incidence,acc,target=system(m,s,environment,fixed)
    row=modes.fixed_mode(mobility,incidence.T@acc-target,np.eye(2),np.ones(2),np.zeros((2,2)),np.asarray(caps),np.asarray(caps),np.zeros(2),selected)
    if row is None:raise Transition('capacity')
    relative=incidence.T@np.asarray(s.v)
    tolerance=64*np.finfo(float).eps*np.sum(abs(incidence),axis=0)*max(float(np.max(abs(np.asarray(s.v)))),1e-30)
    reversed_ports=[i for i,mode in enumerate(selected) if mode in (-1,1) and mode*relative[i]<-tolerance[i]]
    if reversed_ports:raise Transition('zero_slip',reversed_ports)


def trial(m,s,dt,caps,request,isolated,method,event_probe=False,environment=None,fixed=()):
    selected=s.modes
    static=[i for i,mode in enumerate(selected) if mode==0]
    mode='both' if len(static)==2 else 'clutch' if static==[0] else 'brake' if static==[1] else 'free'
    def friction(q,v,state):
        actual_caps=drive.capacity_limits(m,state.thermal_energy,caps,state.pneumatic_state,state.bank_state)
        f=np.zeros(m.mechanical.size);heat=np.zeros(2)
        for i,kind in enumerate(('clutch','brake')):
            if selected[i] not in (-1,1):continue
            incidence=ports.incidence(m.mechanical,q,kind);relative=float(incidence@v)
            tolerance=64*np.finfo(float).eps*np.sum(abs(incidence))*max(float(np.max(abs(v))),1e-30)
            if selected[i]*relative<-tolerance:raise Transition('zero_slip',(i,))
            f-=incidence*selected[i]*actual_caps[i];heat[i]=actual_caps[i]*max(0.,selected[i]*relative)
        return f,heat
    try:
        end=drive.step(m,replace(s.drive,mode=mode),dt,request=request,clutch_capacity=caps[0],brake_capacity=caps[1],
                       isolated=isolated,method=method,state_friction=friction,environment=environment,_event_probe=event_probe,fixed=fixed)
    except drive.CapacityTransition:raise Transition('capacity')
    if not event_probe:fixed_check(m,end,caps,selected,environment,fixed)
    return replace(s,drive=end)


def project(m,s,indices,fixed=()):
    if not indices:return s
    if m.pneumatic_mount is not None:
        from scripts import n10_internal_condensation as elimination
        drive.validate(m,s.drive);q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);n=len(q)
        rate=drive.pneumatic_law.evaluate(drive.pneumatic_plant(m,q),s.drive.pneumatic_state,s.drive.pneumatic_control)[0]
        _,full,_=drive.piston_dynamics.reduced(m,q,v,np.zeros(n),s.drive.pneumatic_state,rate)
        if fixed:ports.Sticking(m.mechanical,q,v,fixed=fixed)
        constraints=np.array([ports.incidence(m.mechanical,q,('clutch','brake')[i]) for i in indices]+[np.eye(n)[i] for i in fixed])
        after,work,_=elimination.project(full,np.r_[v,s.drive.pneumatic_state[5]],n,constraints)
        pneumatic=list(s.drive.pneumatic_state);pneumatic[5]=float(after[-1])
        return replace(s,drive=replace(s.drive,v=tuple(map(float,after[:n])),pneumatic_state=tuple(pneumatic)),projection_work=s.projection_work+work)
    q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);matrix=mechanical.mass(m.mechanical,q);before=float(.5*v@matrix@v)
    g=np.column_stack([ports.incidence(m.mechanical,q,('clutch','brake')[i]) for i in indices])
    if fixed:
        active=np.array([i for i in range(m.mechanical.size) if i not in fixed]);response=np.zeros_like(g)
        response[active]=np.linalg.solve(matrix[np.ix_(active,active)],g[active])
    else:response=arrow_solve(matrix,g,m.mechanical.cells) if m.mechanical.cells>=8 else np.linalg.solve(matrix,g)
    v=v-response@np.linalg.solve(g.T@response,g.T@v);work=float(.5*v@matrix@v-before)
    return replace(s,drive=replace(s.drive,v=tuple(map(float,v))),projection_work=s.projection_work+work)


def accounted(m,s):return drive.accounted(m,s.drive)-s.projection_work


def step(m,s,dt,*,clutch_capacity=0.,brake_capacity=0.,request=0.,isolated=None,method='rk4',event_tolerance=1e-10,environment=None,fixed=()):
    drive.validate(m,s.drive);finite(dt,'step',positive=True);finite(event_tolerance,'event tolerance',positive=True)
    for cap in ((clutch_capacity,) if m.physical_brake else (clutch_capacity,brake_capacity)):finite(cap,'capacity',nonnegative=True)
    caps=(clutch_capacity,brake_capacity);end_time=s.drive.time+dt
    zeros=() if s.modes is None else tuple(i for i,mode in enumerate(s.modes) if mode==0)
    chosen=select(m,s.drive,caps,known_zero=zeros,environment=environment,fixed=fixed)
    if s.modes is not None and chosen!=s.modes:
        s=replace(s,events=(*s.events,dict(time=s.drive.time,bracket_end=s.drive.time,reason='interval_reselection',before=s.modes,after=chosen)))
    s=replace(s,modes=chosen)
    for _ in range(32):
        # Timestamp subtraction can round above the requested interval.
        # Never turn that roundoff into a larger integration step.
        remaining=min(dt,end_time-s.drive.time)
        if remaining<=0:return s
        try:return trial(m,s,remaining,caps,request,isolated,method,environment=environment,fixed=fixed)
        except Transition as failure:
            low=0.;high=remaining;accepted=s;last=failure
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5):break
                mid=(low+high)/2
                try:accepted=trial(m,s,mid,caps,request,isolated,method,environment=environment,fixed=fixed);low=mid
                except Transition as found:high=mid;last=found
            old=s.modes;zero={i for i,mode in enumerate(old) if mode==0}
            if last.reason=='zero_slip':zero.update(last.indices)
            if last.reason in ('capacity','capacity_activation'):
                # The left bracket is still strictly inside the static domain:
                # excluding its valid static mode would have no admissible answer.
                # Advance only the bounded bracket width to the right-hand state.
                accepted=trial(m,accepted,high-low,caps,request,isolated,method,event_probe=True,environment=environment,fixed=fixed)
            accepted=project(m,accepted,tuple(sorted(zero)),fixed)
            selected=select(m,accepted.drive,caps,known_zero=tuple(sorted(zero)),exclude=(old,) if last.reason in ('capacity','capacity_activation') else (),environment=environment,fixed=fixed)
            if selected==old and low<=event_tolerance:raise RuntimeError('Unresolved zero-time mode transition')
            event=dict(time=accepted.drive.time,bracket_start=s.drive.time+low,bracket_end=s.drive.time+high,reason=last.reason,before=old,after=selected)
            s=replace(accepted,modes=selected,events=(*s.events,event))
    raise RuntimeError('Hybrid event budget exhausted')
