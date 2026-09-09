"""Energy-consistent reduced dog/clutch cam reference, not a vendor tooth model.

Fixed housing; two rotary DOFs and one axial engagement DOF. A periodic
piecewise-linear clearance profile and a bistable axial potential are explicit
provisional geometry/retention assumptions. No instantaneous engagement snap.
"""
from dataclasses import dataclass
import math
import numpy as np
from .stage12a2_energy_ports import EnergyError, finite


def real(value,name):
    if type(value) not in (int,float) and not isinstance(value,(np.integer,np.floating)): raise EnergyError('invalid '+name)
    result=float(value); finite(result,name); return result


@dataclass(frozen=True)
class Parameters:
    input_inertia_kg_m2: float = .002
    output_inertia_kg_m2: float = .003
    axial_mass_kg: float = .05
    travel_m: float = .003
    teeth: int = 12
    backlash_half_angle_rad: float = .005
    flank_width_rad: float = .03
    normal_stiffness_N_per_m: float = 1e7
    normal_damping_N_s_per_m: float = 10.
    latch_barrier_J: float = .2
    axial_damping_N_s_per_m: float = 2.
    stop_stiffness_N_per_m: float = 1e7
    stop_damping_N_s_per_m: float = 100.

    def __post_init__(self):
        if isinstance(self.teeth,bool) or not isinstance(self.teeth,int) or self.teeth<2: raise EnergyError('integer tooth count >= 2 required')
        for name in ('input_inertia_kg_m2','output_inertia_kg_m2','axial_mass_kg','travel_m','flank_width_rad','normal_stiffness_N_per_m','stop_stiffness_N_per_m'):
            finite(getattr(self,name),name,positive=True)
        for name in ('backlash_half_angle_rad','normal_damping_N_s_per_m','latch_barrier_J','axial_damping_N_s_per_m','stop_damping_N_s_per_m'):
            finite(getattr(self,name),name,nonnegative=True)
        if self.backlash_half_angle_rad+self.flank_width_rad>=math.pi/self.teeth: raise EnergyError('flank and backlash exceed half a tooth pitch')


@dataclass(frozen=True)
class State:
    time_s: float = 0.
    q: tuple = (0.,0.,0.)
    v: tuple = (0.,0.,0.)
    heat_J: float = 0.
    external_work_J: float = 0.

    def __post_init__(self):
        if not isinstance(self.q,tuple) or not isinstance(self.v,tuple) or len(self.q)!=3 or len(self.v)!=3: raise EnergyError('three owned coordinates and velocities required')
        for value in (*self.q,*self.v,self.time_s,self.external_work_J): finite(value,'state')
        finite(self.heat_J,'heat',nonnegative=True)


def clearance(p,phase):
    """Maximum axial overlap versus periodic relative rotor phase."""
    phase=real(phase,'phase'); pitch=2*math.pi/p.teeth
    wrapped=(phase+pitch/2)%pitch-pitch/2; a=abs(wrapped)
    if a<=p.backlash_half_angle_rad: return p.travel_m,0.,wrapped
    if a>=p.backlash_half_angle_rad+p.flank_width_rad: return 0.,0.,wrapped
    slope=p.travel_m/p.flank_width_rad
    return p.travel_m-slope*(a-p.backlash_half_angle_rad),-math.copysign(slope,wrapped),wrapped


def retention_limit_Nm(p):
    """Static saddle-node limit of THIS tapered profile/double-well model.

Not a tooth-strength, fatigue, impact or vendor-rated torque limit.
"""
    return 16*p.latch_barrier_J/(3*math.sqrt(3)*p.flank_width_rad)


def evaluate(p,q,v,loads=(0.,0.,0.)):
    if len(q)!=3 or len(v)!=3 or len(loads)!=3: raise EnergyError('three coordinate, velocity and load components required')
    q=tuple(real(value,'coordinate') for value in q); v=tuple(real(value,'velocity') for value in v); loads=tuple(real(value,'load') for value in loads)
    h,hprime,phase=clearance(p,q[0]-q[1]); x=q[2]; vx=v[2]; relative_speed=v[0]-v[1]
    penetration=max(0.,x-h); closing=vx-hprime*relative_speed
    elastic=p.normal_stiffness_N_per_m*penetration
    dissipative=p.normal_damping_N_s_per_m*max(closing,0.) if penetration>0 else 0.
    contact=elastic+dissipative
    force=np.array([contact*hprime,-contact*hprime,-contact])
    contact_energy=.5*p.normal_stiffness_N_per_m*penetration**2
    heat=dissipative*closing
    potential_rate=elastic*closing
    s=x/p.travel_m; barrier=p.latch_barrier_J
    latch_energy=16*barrier*s*s*(s-1)**2
    latch_gradient=32*barrier/p.travel_m*s*(s-1)*(2*s-1)
    force[2]-=latch_gradient+p.axial_damping_N_s_per_m*vx
    heat+=p.axial_damping_N_s_per_m*vx*vx; potential_rate+=latch_gradient*vx
    stop_energy=0.
    # The tooth-clearance potential already supplies the upper/bottoming stop.
    # Only the separate withdrawal stop is added here; no duplicated stiffness.
    if x<0:
        overlap=-x; direction=1.
        stop_closing=-direction*vx; stop_elastic=p.stop_stiffness_N_per_m*overlap
        stop_loss=p.stop_damping_N_s_per_m*max(stop_closing,0.)
        force[2]+=direction*(stop_elastic+stop_loss)
        stop_energy=.5*p.stop_stiffness_N_per_m*overlap**2
        potential_rate+=stop_elastic*stop_closing; heat+=stop_loss*stop_closing
    return {'force':force+np.asarray(loads),'potential_J':contact_energy+latch_energy+stop_energy,
            'heat_power_W':heat,'potential_rate_W':potential_rate,'external_power_W':float(np.dot(loads,v)),
            'contact_penetration_m':penetration,'allowed_overlap_m':h,'phase_rad':phase,
            'contact_force_N':contact,'contact_torque_Nm':contact*hprime}


def energy(p,state):
    mass=np.array([p.input_inertia_kg_m2,p.output_inertia_kg_m2,p.axial_mass_kg])
    return .5*np.dot(mass,np.asarray(state.v)**2)+evaluate(p,state.q,state.v)['potential_J']


def step(p,state,dt,loads=lambda time,q,v:(0.,0.,0.)):
    """Fixed-step reference. Timestep/impact refinement remains caller-owned."""
    finite(dt,'timestep',positive=True)
    mass=np.array([p.input_inertia_kg_m2,p.output_inertia_kg_m2,p.axial_mass_kg])
    initial=np.r_[state.q,state.v,state.heat_J,state.external_work_J]
    def rhs(time,y):
        result=evaluate(p,y[:3],y[3:6],loads(time,tuple(y[:3]),tuple(y[3:6])))
        return np.r_[y[3:6],result['force']/mass,result['heat_power_W'],result['external_power_W']]
    k1=rhs(state.time_s,initial); k2=rhs(state.time_s+.5*dt,initial+.5*dt*k1)
    k3=rhs(state.time_s+.5*dt,initial+.5*dt*k2); k4=rhs(state.time_s+dt,initial+dt*k3)
    final=initial+dt/6*(k1+2*k2+2*k3+k4)
    return State(state.time_s+dt,tuple(map(float,final[:3])),tuple(map(float,final[3:6])),float(final[6]),float(final[7]))
