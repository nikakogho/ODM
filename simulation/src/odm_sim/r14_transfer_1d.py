"""Continuous fixed-fixture 1D launch/capture/drive transfer benchmark.

This tests a join, not 3D flight, a real launcher, receiver qualification or
human motion. Cable mass/waves and electrical dynamics are not represented.
"""
from dataclasses import dataclass,asdict,replace
import hashlib
import json
import math
from .r03_friction import couple
from .stage12a2_energy_ports import finite, rotor_step


@dataclass(frozen=True)
class Parameters:
    projectile_mass: float = .45
    radius: float = .03
    output_inertia: float = .00018
    drive_output_referred_inertia: float = .06
    cable_stiffness: float = 2000.
    cable_damping: float = 2.
    launch_peak_force: float = 350.
    launch_stroke: float = .45
    initial_length: float = .1
    available_length: float = 25.
    receiver_position: float = 3.
    receiver_stiffness: float = 4000.
    receiver_damping: float = 20.
    receiver_travel_limit: float = .3
    launch_tail_force: float = .5
    retrieval_tail_force: float = 40.
    drag_speed_scale: float = .02
    clutch_capacity_nm: float = 10.
    engagement_delay: float = .05
    engagement_ramp: float = .1
    target_tension: float = 100.
    drive_force_limit: float = 250.
    drive_speed_damping: float = 200.
    dt: float = .0001
    # Zero width retains the historical constant-radius benchmark. Positive
    # width selects annular wound storage: radius is the core radius and
    # output_inertia includes all permanently rotating hardware, excluding rope.
    winding_width: float = 0.
    winding_diameter: float = .005
    winding_packing: float = .8
    winding_density: float = .015
    winding_flange: float = .08
    output_brake_capacity: float = 0.
    output_brake_start: float = 1e9
    output_brake_ramp: float = .03
    drive_off_time: float = 1e9
    clutch_open_time: float = 1e9
    automatic_hold_brake: bool = False
    hold_settle_time: float = .1
    hold_speed_limit: float = .01
    hold_tension_tolerance: float = 2.

    def __post_init__(self):
        for k,v in asdict(self).items():
            if k!='automatic_hold_brake': finite(v,k,nonnegative=True)
        if type(self.automatic_hold_brake) is not bool: raise ValueError('Automatic hold flag must be boolean')
        for k in ('projectile_mass','radius','output_inertia','drive_output_referred_inertia','cable_stiffness','launch_stroke','initial_length','available_length','receiver_position','receiver_stiffness','receiver_travel_limit','drag_speed_scale','engagement_ramp','dt'):
            finite(getattr(self,k),k,positive=True)
        finite(self.output_brake_ramp,'output brake ramp',positive=True)
        for k in ('hold_settle_time','hold_speed_limit','hold_tension_tolerance'): finite(getattr(self,k),k,positive=True)
        if not self.initial_length+self.launch_stroke<self.receiver_position<self.available_length: raise ValueError('Invalid launch/receiver/inventory geometry')
        if self.winding_width:
            for k in ('winding_diameter','winding_packing','winding_density','winding_flange'):
                finite(getattr(self,k),k,positive=True)
            if self.winding_packing>1 or geometry(self,0.)[0]>=self.winding_flange:
                raise ValueError('Wound inventory exceeds packing/flange domain')
        # Explicit solver bound is conservative for the uncoupled axial modes;
        # actual refinement still required at capture and friction transitions.
        mass=self.output_inertia/geometry(self,0.)[0]**2
        omega=math.sqrt(self.cable_stiffness*(1/self.projectile_mass+1/mass)+self.receiver_stiffness/self.projectile_mass)
        if self.dt*omega>.05: raise ValueError('Timestep outside transfer benchmark bound')


@dataclass(frozen=True)
class State:
    tick: int
    x: float
    v: float
    paid: float
    u: float
    drive_u: float
    captured: bool = False
    capture_tick: int = -1
    drive_work: float = 0.
    cable_heat: float = 0.
    receiver_heat: float = 0.
    tail_heat: float = 0.
    clutch_heat: float = 0.
    maximum_energy_residual: float = 0.
    transported_energy: float = 0.
    brake_heat: float = 0.
    brake_housing_impulse: float = 0.
    hold_candidate_tick: int = -1
    hold_brake_tick: int = -1


def geometry(p,paid):
    """Radius, physical rotating inertia, and dr/d(paid length)."""
    if not p.winding_width: return p.radius,p.output_inertia,0.
    stored=p.available_length-paid
    if not 0<=stored<=p.available_length: raise ValueError('Wound inventory outside domain')
    alpha=p.winding_diameter**2/(4*p.winding_width*p.winding_packing)
    r=math.sqrt(p.radius**2+alpha*stored)
    inertia=p.output_inertia+p.winding_density*(p.radius**2*stored+.5*alpha*stored**2)
    return r,inertia,-alpha/(2*r)


def initial(p): return State(0,p.initial_length,0.,p.initial_length,0.,0.)


def energy(p,s):
    radius,inertia,_=geometry(p,s.paid)
    extension=max(0.,s.x-s.paid)
    receiver=s.x-p.receiver_position if s.captured else max(0.,s.x-p.receiver_position)
    spring=max(0.,p.launch_stroke-(s.x-p.initial_length))
    return (.5*p.projectile_mass*s.v**2+.5*inertia*(s.u/radius)**2
            +.5*p.drive_output_referred_inertia*(s.drive_u/radius)**2
            +.5*p.cable_stiffness*extension**2+.5*p.receiver_stiffness*receiver**2
            +.5*p.launch_peak_force/p.launch_stroke*spring**2)


def control(p,s):
    elapsed=(s.tick-s.capture_tick)*p.dt-p.engagement_delay if s.captured else -1.
    fraction=max(0.,min(1.,elapsed/p.engagement_ramp))
    fraction=fraction*fraction*(3-2*fraction)
    tail=p.launch_tail_force+(p.retrieval_tail_force-p.launch_tail_force)*fraction
    # Tail always resists velocity. At stationary loaded hold its tanh model
    # contributes zero: it is not asserted to create static tail preload.
    force=max(-p.drive_force_limit,min(p.drive_force_limit,-p.target_tension-p.drive_speed_damping*s.drive_u))*fraction
    if s.tick*p.dt>=p.drive_off_time: force=0.
    return fraction,tail,force


def loads(p,s,x,v,paid,u,drive_u):
    extension=max(0.,x-paid); elastic=p.cable_stiffness*extension
    tension=max(0.,elastic+p.cable_damping*(v-u)) if extension>0 else 0.
    rx=x-p.receiver_position
    receiver=p.receiver_stiffness*rx+p.receiver_damping*v if s.captured else max(0.,p.receiver_stiffness*rx+p.receiver_damping*v) if rx>0 else 0.
    launch=p.launch_peak_force/p.launch_stroke*max(0.,p.launch_stroke-(x-p.initial_length))
    fraction,tail,force=control(p,s)
    drag=tail*math.tanh(u/p.drag_speed_scale)
    cable_heat=(tension-elastic)*(v-u) if extension>0 else 0.
    receiver_elastic=p.receiver_stiffness*rx if s.captured or rx>0 else 0.
    return tension,receiver,launch,drag,force,cable_heat,(receiver-receiver_elastic)*v


def validate(p,s):
    if not isinstance(s,State) or type(s.tick) is not int or s.tick<0 or type(s.captured) is not bool: raise ValueError('Invalid transfer state')
    for k,v in asdict(s).items():
        if k not in ('captured','tick','capture_tick','hold_candidate_tick','hold_brake_tick'): finite(v,k)
    if type(s.capture_tick) is not int or (not s.captured and s.capture_tick!=-1) or (s.captured and not 0<=s.capture_tick<=s.tick): raise ValueError('Invalid capture event state')
    for key in ('hold_candidate_tick','hold_brake_tick'):
        value=getattr(s,key)
        if type(value) is not int or not -1<=value<=s.tick or (value>=0 and not s.captured): raise ValueError('Invalid hold event state')
    if not p.automatic_hold_brake and (s.hold_candidate_tick!=-1 or s.hold_brake_tick!=-1): raise ValueError('Cannot discard active hold controller state')
    for k in ('cable_heat','receiver_heat','tail_heat','clutch_heat','brake_heat','maximum_energy_residual'):
        finite(getattr(s,k),k,nonnegative=True)
    if not 0<s.paid<p.available_length: raise ValueError('Inventory limit: end-stop dynamics not modeled')
    if s.captured and abs(s.x-p.receiver_position)>p.receiver_travel_limit: raise ValueError('Receiver travel domain exceeded')


def step(p,s):
    return _step(p,s,None,())


def driven_step(p,s,extra,port):
    """Common RK stages for an owned drive subsystem, with no second rotor.

    port(extra_state, output_line_speed, radius, requested_force) returns
    actual output force and extra derivatives. Switching is frozen by its
    owner for this step. The caller owns extra state/snapshot/energy auditing.
    """
    if not callable(port) or not extra: raise ValueError('Owned drive port/state required')
    for value in extra: finite(value,'drive subsystem state')
    return _step(p,s,port,tuple(extra))


def _step(p,s,driver,extra):
    validate(p,s)
    if p.automatic_hold_brake and s.hold_brake_tick<0:
        tension=loads(p,s,s.x,s.v,s.paid,s.u,s.drive_u)[0]
        quiet=(s.captured and s.tick*p.dt<min(p.drive_off_time,p.clutch_open_time)
               and max(abs(s.u),abs(s.drive_u))<p.hold_speed_limit
               and abs(tension-p.target_tension)<p.hold_tension_tolerance)
        candidate=(s.hold_candidate_tick if s.hold_candidate_tick>=0 else s.tick) if quiet else -1
        latched=s.tick if candidate>=0 and s.tick-candidate>=math.ceil(p.hold_settle_time/p.dt) else -1
        s=replace(s,hold_candidate_tick=candidate,hold_brake_tick=latched)
    fraction,_,_=control(p,s); capacity=p.clutch_capacity_nm*fraction
    if s.tick*p.dt>=p.clutch_open_time: capacity=0.
    brake_start=min(p.output_brake_start,s.hold_brake_tick*p.dt) if s.hold_brake_tick>=0 else p.output_brake_start
    brake=p.output_brake_capacity*max(0.,min(1.,(s.tick*p.dt-brake_start)/p.output_brake_ramp))
    def ground(vd,u,paid):
        if not brake: return vd,u,0.,0.
        radius,inertia,_=geometry(p,paid)
        # A locked clutch transmits the drum brake to both inertias. Braking
        # only the drum then re-coupling creates O(dt) creep and false slip heat.
        locked=capacity>0. and vd==u and brake*p.drive_output_referred_inertia/(inertia+p.drive_output_referred_inertia)<=capacity
        if locked: inertia+=p.drive_output_referred_inertia
        row=rotor_step(inertia,u/radius,0.,0.,brake,p.dt/2)
        new=row['omega_rad_per_s']*radius
        return new if locked else vd,new,row['brake_work_j'],-inertia*(new-u)/radius
    def coupling(vd,vo,paid):
        radius,inertia,_=geometry(p,paid)
        row=couple(p.drive_output_referred_inertia,inertia,vd/radius,vo/radius,0.,0.,capacity,capacity,p.dt/2)
        return row['w1']*radius,row['w2']*radius,row['heat']
    vd,vo,bq1,bi1=ground(s.drive_u,s.u,s.paid)
    vd,vo,q1=coupling(vd,vo,s.paid)
    y=(s.x,s.v,s.paid,vo,vd,s.drive_work,s.cable_heat,s.receiver_heat,s.tail_heat,s.transported_energy,s.brake_housing_impulse)+extra
    class Unlock(Exception): pass
    def rhs(z,locked):
        x,v,paid,u,du,*_=z
        tension,receiver,launch,drag,force,ch,rh=loads(p,s,x,v,paid,u,du)
        radius,inertia,dr_dpaid=geometry(p,paid)
        extra_rates=()
        if driver is not None:
            force,extra_rates=driver(z[11:],du,radius,force)
            if len(extra_rates)!=len(extra):raise ValueError('Drive derivative count mismatch')
            for value in (force,*extra_rates):finite(value,'drive port derivative')
        radius_rate=dr_dpaid*u
        output_acc=(tension-drag)*radius**2/inertia+radius_rate*u/radius
        drive_acc=force*radius**2/p.drive_output_referred_inertia+radius_rate*du/radius
        static_brake_torque=0.
        if locked:
            common_acc=(tension-drag+force)*radius**2/(inertia+p.drive_output_referred_inertia)+radius_rate*u/radius
            if u==0. and du==0. and abs((tension-drag+force)*radius)<=brake:
                common_acc=0.;static_brake_torque=(tension-drag+force)*radius
            transmitted=(inertia/radius**2*(common_acc-radius_rate*u/radius)-(tension-drag))*radius+static_brake_torque
            if abs(transmitted)>capacity: raise Unlock()
            output_acc=drive_acc=common_acc
        elif u==0. and abs((tension-drag)*radius)<=brake:
            output_acc=0.;static_brake_torque=(tension-drag)*radius
        return (v,(launch-tension-receiver)/p.projectile_mass,u,output_acc,drive_acc,
                force*du,ch,rh,drag*u,.5*p.winding_density*u**3 if p.winding_width else 0.,static_brake_torque)+tuple(extra_rates)
    def shifted(k,f): return tuple(a+p.dt*f*b for a,b in zip(y,k))
    def integrate(locked):
        k1=rhs(y,locked); k2=rhs(shifted(k1,.5),locked); k3=rhs(shifted(k2,.5),locked); k4=rhs(shifted(k3,1.),locked)
        return tuple(a+p.dt*(b+2*c+2*d+f)/6 for a,b,c,d,f in zip(y,k1,k2,k3,k4))
    # A feasible common-speed constraint transmits torque without slip heat.
    # Unresolved slip/lock switching remains exposed by timestep refinement.
    try: z=integrate(vd==vo and capacity>0.)
    except Unlock: z=integrate(False)
    vd,vo,q2=coupling(z[4],z[3],z[2])
    vd,vo,bq2,bi2=ground(vd,vo,z[2])
    # One-way ideal latch at the receiver. At first crossing both pre/post
    # potential laws coincide; no position, velocity or stored energy resets.
    captured=s.captured or z[0]>=p.receiver_position
    tick=s.tick+1
    result=State(tick,z[0],z[1],z[2],vo,vd,captured,tick if captured and not s.captured else s.capture_tick,
                 *z[5:9],s.clutch_heat+q1+q2,s.maximum_energy_residual,z[9],s.brake_heat+bq1+bq2,z[10]+bi1+bi2,
                 s.hold_candidate_tick,s.hold_brake_tick)
    residual=energy(p,result)+result.cable_heat+result.receiver_heat+result.tail_heat+result.clutch_heat+result.brake_heat+result.transported_energy-result.drive_work-energy(p,initial(p))
    if not all(math.isfinite(v) for v in (residual,result.x,result.paid)): raise ValueError('Nonfinite transfer result')
    if not 0<result.paid<p.available_length: raise ValueError('Inventory limit: end-stop dynamics not modeled')
    if captured and abs(result.x-p.receiver_position)>p.receiver_travel_limit: raise ValueError('Receiver travel domain exceeded')
    result=replace(result,maximum_energy_residual=max(s.maximum_energy_residual,abs(residual)))
    return (result,tuple(z[11:])) if driver is not None else result


def snapshot(p,s):
    validate(p,s)
    doc=dict(kind='R14_FIXED_FIXTURE_1D',parameters=asdict(p),state=asdict(s),hardware_predictive=False)
    doc['sha256']=hashlib.sha256(json.dumps(doc,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return doc


def restore(p,doc):
    if not isinstance(doc,dict) or set(doc)!={'kind','parameters','state','hardware_predictive','sha256'}: raise ValueError('Invalid transfer snapshot')
    raw={k:v for k,v in doc.items() if k!='sha256'}
    if doc['kind']!='R14_FIXED_FIXTURE_1D' or doc['hardware_predictive'] is not False or doc['parameters']!=asdict(p) or hashlib.sha256(json.dumps(raw,sort_keys=True,allow_nan=False).encode()).hexdigest()!=doc['sha256']: raise ValueError('Changed transfer snapshot')
    s=State(**doc['state'])
    validate(p,s)
    if snapshot(p,s)!=doc: raise ValueError('Noncanonical transfer snapshot')
    return s
