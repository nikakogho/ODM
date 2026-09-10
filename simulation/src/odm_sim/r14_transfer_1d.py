"""Continuous fixed-fixture 1D launch/capture/drive transfer benchmark.

This tests a join, not 3D flight, a real launcher, receiver qualification or
human motion. Cable mass/waves and electrical dynamics are not represented.
"""
from dataclasses import dataclass,asdict,replace
import hashlib
import json
import math
from .r03_friction import couple
from .stage12a2_energy_ports import finite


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

    def __post_init__(self):
        for k,v in asdict(self).items():
            finite(v,k,nonnegative=True)
        for k in ('projectile_mass','radius','output_inertia','drive_output_referred_inertia','cable_stiffness','launch_stroke','initial_length','available_length','receiver_position','receiver_stiffness','receiver_travel_limit','drag_speed_scale','engagement_ramp','dt'):
            finite(getattr(self,k),k,positive=True)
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
        if k not in ('captured','tick','capture_tick'): finite(v,k)
    if type(s.capture_tick) is not int or (not s.captured and s.capture_tick!=-1) or (s.captured and not 0<=s.capture_tick<=s.tick): raise ValueError('Invalid capture event state')
    for k in ('cable_heat','receiver_heat','tail_heat','clutch_heat','maximum_energy_residual'):
        finite(getattr(s,k),k,nonnegative=True)
    if not 0<s.paid<p.available_length: raise ValueError('Inventory limit: end-stop dynamics not modeled')
    if s.captured and abs(s.x-p.receiver_position)>p.receiver_travel_limit: raise ValueError('Receiver travel domain exceeded')


def step(p,s):
    validate(p,s)
    fraction,_,_=control(p,s); capacity=p.clutch_capacity_nm*fraction
    def coupling(vd,vo,paid):
        radius,inertia,_=geometry(p,paid)
        row=couple(p.drive_output_referred_inertia,inertia,vd/radius,vo/radius,0.,0.,capacity,capacity,p.dt/2)
        return row['w1']*radius,row['w2']*radius,row['heat']
    vd,vo,q1=coupling(s.drive_u,s.u,s.paid)
    y=(s.x,s.v,s.paid,vo,vd,s.drive_work,s.cable_heat,s.receiver_heat,s.tail_heat,s.transported_energy)
    class Unlock(Exception): pass
    def rhs(z,locked):
        x,v,paid,u,du,*_=z
        tension,receiver,launch,drag,force,ch,rh=loads(p,s,x,v,paid,u,du)
        radius,inertia,dr_dpaid=geometry(p,paid)
        radius_rate=dr_dpaid*u
        output_acc=(tension-drag)*radius**2/inertia+radius_rate*u/radius
        drive_acc=force*radius**2/p.drive_output_referred_inertia+radius_rate*du/radius
        if locked:
            common_acc=(tension-drag+force)*radius**2/(inertia+p.drive_output_referred_inertia)+radius_rate*u/radius
            transmitted=(inertia/radius**2*(common_acc-radius_rate*u/radius)-(tension-drag))*radius
            if abs(transmitted)>capacity: raise Unlock()
            output_acc=drive_acc=common_acc
        return (v,(launch-tension-receiver)/p.projectile_mass,u,output_acc,drive_acc,
                force*du,ch,rh,drag*u,.5*p.winding_density*u**3 if p.winding_width else 0.)
    def shifted(k,f): return tuple(a+p.dt*f*b for a,b in zip(y,k))
    def integrate(locked):
        k1=rhs(y,locked); k2=rhs(shifted(k1,.5),locked); k3=rhs(shifted(k2,.5),locked); k4=rhs(shifted(k3,1.),locked)
        return tuple(a+p.dt*(b+2*c+2*d+f)/6 for a,b,c,d,f in zip(y,k1,k2,k3,k4))
    # A feasible common-speed constraint transmits torque without slip heat.
    # Unresolved slip/lock switching remains exposed by timestep refinement.
    try: z=integrate(vd==vo and capacity>0.)
    except Unlock: z=integrate(False)
    vd,vo,q2=coupling(z[4],z[3],z[2])
    # One-way ideal latch at the receiver. At first crossing both pre/post
    # potential laws coincide; no position, velocity or stored energy resets.
    captured=s.captured or z[0]>=p.receiver_position
    tick=s.tick+1
    result=State(tick,z[0],z[1],z[2],vo,vd,captured,tick if captured and not s.captured else s.capture_tick,
                 *z[5:9],s.clutch_heat+q1+q2,s.maximum_energy_residual,z[9])
    residual=energy(p,result)+result.cable_heat+result.receiver_heat+result.tail_heat+result.clutch_heat+result.transported_energy-result.drive_work-energy(p,initial(p))
    if not all(math.isfinite(v) for v in (residual,result.x,result.paid)): raise ValueError('Nonfinite transfer result')
    if not 0<result.paid<p.available_length: raise ValueError('Inventory limit: end-stop dynamics not modeled')
    if captured and abs(result.x-p.receiver_position)>p.receiver_travel_limit: raise ValueError('Receiver travel domain exceeded')
    return replace(result,maximum_energy_residual=max(s.maximum_energy_residual,abs(residual)))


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
