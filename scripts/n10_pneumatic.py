"""Bounded pneumatic/spring/pad reference; NOT a calibrated PFS47 model.

Finite ideal-gas reservoir/chamber, nozzle-equivalent restrictions, compliant
non-adhesive stops and explicit exported mass/energy. Unknown dead volume,
flow area, spring curve and piston travel are sensitivity parameters. No
regulator, refill, valve-coil power or valve-delay qualification is implied.
"""
from dataclasses import dataclass,field,replace
import math
import numpy as np

NAMES=('reservoir_mass','reservoir_energy','chamber_mass','chamber_energy',
       'piston_position','piston_velocity','mass_export','enthalpy_export',
       'ambient_work','heat_export')


@dataclass(frozen=True)
class Parameters:
    reservoir_volume: float = .001
    dead_volume: float = .00002
    piston_area: float = math.pi*(4.625*.0254)**2/4
    piston_mass: float = .25
    spring_preload: float = 4595.*1.02
    spring_stiffness: float = 1e6
    piston_damping: float = 100.
    pad_stiffness: float = 5e7
    pad_damping: float = 200.
    stop_position: float = .002
    stop_stiffness: float = 1e8
    stop_damping: float = 200.
    supply_area: float = 1e-6
    vent_area: float = 1e-6
    reservoir_conductance: float = .1
    chamber_conductance: float = .3
    ambient_pressure: float = 101325.
    ambient_temperature: float = 298.15
    gas_constant: float = 287.05
    gamma: float = 1.4
    piston_gravity: float = 0.
    flow_viscosity_Pa_s: float = 0.
    restriction_length_m: float = .001
    discharge_coefficient: float = .7
    parallel_flow_paths: int = 1
    bidirectional_supply: bool = False

    def __post_init__(self):
        nonnegative={'spring_preload','spring_stiffness','piston_damping','pad_damping','stop_damping','supply_area','vent_area','reservoir_conductance','chamber_conductance','flow_viscosity_Pa_s','restriction_length_m'}
        for key,value in vars(self).items():
            if key=='bidirectional_supply':
                if type(value) is not bool:raise ValueError('Explicit inlet topology boolean required')
                continue
            if key=='piston_gravity':
                if type(value) not in (int,float) or not math.isfinite(value):raise ValueError('Finite piston gravity required')
                continue
            if type(value) not in (int,float) or not math.isfinite(value) or (value<0 if key in nonnegative else value<=0):raise ValueError('Finite physical pneumatic parameter required')
        if self.gamma<=1:raise ValueError('Gas gamma must exceed one')
        if self.discharge_coefficient>1 or type(self.parallel_flow_paths) is not int or not 1<=self.parallel_flow_paths<=4:raise ValueError('Bounded flow coefficient and one to four parallel paths required')
        closed=(self.piston_mass*self.piston_gravity-self.spring_preload)/(self.spring_stiffness+self.pad_stiffness)
        if self.dead_volume+self.piston_area*closed<=0:raise ValueError('Positive closed chamber volume required')

    @property
    def cv(self):return self.gas_constant/(self.gamma-1)
    @property
    def cp(self):return self.gamma*self.cv


@dataclass(frozen=True)
class Control:
    release: bool = False
    powered: bool = True
    supply_stuck_open: bool = False
    exhaust_blocked: bool = False
    leakage_area: float = 0.

    def __post_init__(self):
        for key in ('release','powered','supply_stuck_open','exhaust_blocked'):
            if type(getattr(self,key)) is not bool:raise ValueError('Boolean valve condition required')
        if type(self.leakage_area) not in (int,float) or not math.isfinite(self.leakage_area) or self.leakage_area<0:raise ValueError('Nonnegative finite leakage area required')


def mass_flow(p,upstream_pressure,upstream_temperature,downstream_pressure,area):
    """Isentropic nozzle-equivalent flow; area includes discharge coefficient."""
    if any(not math.isfinite(x) or x<=0 for x in (upstream_pressure,upstream_temperature,downstream_pressure)) or not math.isfinite(area) or area<0:raise ValueError('Positive absolute gas inputs required')
    if upstream_pressure<=downstream_pressure or area==0:return 0.
    g=p.gamma;critical=(2/(g+1))**(g/(g-1))
    # Same isentropic law: r^(2/g) * (1 - r^((g-1)/g)).
    # Difference-of-powers loses the exhaust flow near pressure equality.
    # Preserve the pressure difference before forming log(r); no deadband,
    # pressure clipping or finite-flow cutoff is introduced.
    log_ratio=(math.log(critical) if downstream_pressure<=critical*upstream_pressure
               else math.log1p(-(upstream_pressure-downstream_pressure)/upstream_pressure))
    difference=math.exp(2/g*log_ratio)*(-math.expm1((g-1)/g*log_ratio))
    inviscid=area*upstream_pressure/math.sqrt(p.gas_constant*upstream_temperature)*math.sqrt(2*g/(g-1)*difference)
    if p.flow_viscosity_Pa_s==0:return inviscid
    from scripts.n10_viscous_restriction import blend
    return blend(inviscid,area_m2=area,upstream_Pa=upstream_pressure,downstream_Pa=downstream_pressure,temperature_K=upstream_temperature,
                 gas_constant=p.gas_constant,viscosity_Pa_s=p.flow_viscosity_Pa_s,length_m=p.restriction_length_m,
                 discharge_coefficient=p.discharge_coefficient,parallel_paths=p.parallel_flow_paths)


def initial(p,reservoir_gauge_pressure=85*6894.757293):
    if not math.isfinite(reservoir_gauge_pressure) or reservoir_gauge_pressure<0:raise ValueError('Finite nonnegative charge pressure required')
    x=(p.piston_mass*p.piston_gravity-p.spring_preload)/(p.spring_stiffness+p.pad_stiffness)
    mr=(p.ambient_pressure+reservoir_gauge_pressure)*p.reservoir_volume/(p.gas_constant*p.ambient_temperature)
    mc=p.ambient_pressure*(p.dead_volume+p.piston_area*x)/(p.gas_constant*p.ambient_temperature)
    # Initialize U from pV/(gamma-1), avoiding an unnecessary mass*cv*T
    # round trip at exactly pressure-balanced, zero-preload states.
    ur=(p.ambient_pressure+reservoir_gauge_pressure)*p.reservoir_volume/(p.gamma-1)
    uc=p.ambient_pressure*(p.dead_volume+p.piston_area*x)/(p.gamma-1)
    return np.array((mr,ur,mc,uc,x,0.,0.,0.,0.,0.))


def gas(p,state):
    y=np.asarray(state,dtype=float)
    if y.shape!=(10,) or not np.all(np.isfinite(y)) or min(y[:4])<=0:raise ValueError('Complete positive gas state required')
    volume=p.dead_volume+p.piston_area*y[4]
    if volume<=0:raise ValueError('Nonpositive moving chamber volume')
    # Algebraically identical pressure, evaluated relative to ambient so an
    # exactly balanced pV state does not create a tiny spurious vent/contact.
    pr=p.ambient_pressure+((p.gamma-1)*y[1]-p.ambient_pressure*p.reservoir_volume)/p.reservoir_volume
    pc=p.ambient_pressure+((p.gamma-1)*y[3]-p.ambient_pressure*volume)/volume
    return (pr,y[1]/(y[0]*p.cv),pc,y[3]/(y[2]*p.cv))


def contacts(p,x,v):
    pad_elastic=p.pad_stiffness*max(0.,-x)
    stop_elastic=p.stop_stiffness*max(0.,x-p.stop_position)
    pad=max(0.,pad_elastic-p.pad_damping*v) if x<0 else 0.
    stop=max(0.,stop_elastic+p.stop_damping*v) if x>p.stop_position else 0.
    heat=(pad-pad_elastic)*(-v)+(stop-stop_elastic)*v
    return pad,stop,heat


def derivative_steps(p,state,control,steps,*,flow_fractions=None):
    """Resolve near-equal pressure branches without changing the flow law.

    Only numerical perturbations shrink. No pressure/flow deadband, altered
    state, looser integration tolerance or erased mass/energy is introduced.
    """
    y=np.asarray(state);result=np.array(steps,dtype=float,copy=True)
    if result.shape!=(10,) or not np.all(np.isfinite(result)) or np.any(result<=0):raise ValueError('Ten positive derivative steps required')
    pr,_,pc,_=gas(p,y);volume=p.dead_volume+p.piston_area*y[4]
    release=control.release and control.powered
    fractions=(float(release),float(not release)) if flow_fractions is None else flow_fractions
    supply=p.supply_area*(1. if control.supply_stuck_open else fractions[0])
    exhaust=(0. if control.exhaust_blocked else p.vent_area*fractions[1])+control.leakage_area
    reservoir_gaps=[];chamber_gaps=[]
    # At equality the ideal square-root law has no finite derivative. Retain
    # the original symmetric numerical secant within 1 micro-Pascal instead
    # of treating round-off as a resolved one-sided flow branch. This changes
    # only the Newton approximation, never physical pressure or mass flow.
    inlet_gap=abs(pr-pc) if p.bidirectional_supply else pr-pc
    if supply>0 and inlet_gap>1e-6:reservoir_gaps.append(inlet_gap);chamber_gaps.append(inlet_gap)
    if exhaust>0 and abs(pc-p.ambient_pressure)>1e-6:chamber_gaps.append(abs(pc-p.ambient_pressure))
    for index,gaps,vol in ((1,reservoir_gaps,p.reservoir_volume),(3,chamber_gaps,volume)):
        if gaps:
            pressure_step=.01*min(gaps)
            floor=32*np.finfo(float).eps*max(1.,abs(y[index]))
            result[index]=min(result[index],max(floor,pressure_step*vol/(p.gamma-1)))
    if chamber_gaps:
        pressure_step=.01*min(chamber_gaps)
        floor=32*np.finfo(float).eps*max(.001,abs(y[4]))
        result[4]=min(result[4],max(floor,pressure_step*volume/(pc*p.piston_area)))
    return result


def accounted(p,state):
    y=np.asarray(state);x,v=y[4:6]
    stored=(p.spring_preload-p.piston_mass*p.piston_gravity)*x+.5*p.spring_stiffness*x*x+.5*p.piston_mass*v*v
    stored+=.5*p.pad_stiffness*min(0.,x)**2+.5*p.stop_stiffness*max(0.,x-p.stop_position)**2
    return float(y[1]+y[3]+stored+sum(y[7:]))


def evaluate(p,state,control,*,flow_fractions=None):
    if not isinstance(control,Control):raise ValueError('Explicit pneumatic valve state required')
    y=np.asarray(state);pr,tr,pc,tc=gas(p,y);x,v=y[4:6]
    release=control.release and control.powered
    if flow_fractions is None:fractions=(float(release),float(not release))
    else:
        fractions=np.asarray(flow_fractions,dtype=float)
        if fractions.shape!=(2,) or not np.all(np.isfinite(fractions)) or np.any(fractions<0) or np.any(fractions>1):raise ValueError('Two bounded physical valve area fractions required')
    inlet_area=p.supply_area*(1. if control.supply_stuck_open else fractions[0])
    reverse=p.bidirectional_supply and pc>pr
    supply=-mass_flow(p,pc,tc,pr,inlet_area) if reverse else mass_flow(p,pr,tr,pc,inlet_area)
    exhaust_area=(0. if control.exhaust_blocked else p.vent_area*fractions[1])+control.leakage_area
    if pc>=p.ambient_pressure:
        vent=mass_flow(p,pc,tc,p.ambient_pressure,exhaust_area);enthalpy=vent*p.cp*tc
    else:
        vent=-mass_flow(p,p.ambient_pressure,p.ambient_temperature,pc,exhaust_area);enthalpy=vent*p.cp*p.ambient_temperature
    qr=p.reservoir_conductance*(p.ambient_temperature-tr)
    qc=p.chamber_conductance*(p.ambient_temperature-tc)
    pad,stop,contact_heat=contacts(p,x,v)
    force=(pc-p.ambient_pressure)*p.piston_area-p.spring_preload-p.spring_stiffness*x-p.piston_damping*v+pad-stop+p.piston_mass*p.piston_gravity
    advected=supply*p.cp*(tc if reverse else tr)
    rates=np.array((-supply,-advected+qr,supply-vent,advected-enthalpy-pc*p.piston_area*v+qc,
                    v,force/p.piston_mass,vent,enthalpy,p.ambient_pressure*p.piston_area*v,
                    -qr-qc+p.piston_damping*v*v+contact_heat))
    return rates,dict(reservoir_pressure_Pa=pr,chamber_pressure_Pa=pc,reservoir_temperature_K=tr,chamber_temperature_K=tc,
                      pad_force_N=pad,supply_flow_kg_s=supply,vent_flow_kg_s=vent,piston_position_m=x)


@dataclass(frozen=True)
class Brake:
    # Plant represents the aggregate active calipers and their ONE reservoir.
    plant: Parameters = field(default_factory=Parameters)
    friction_coefficient: float = .45
    braking_radius_m: float = .079502
    initial_charge_Pa: float = 85*6894.757293
    piston_axis_local: tuple = (0.,1.,0.)

    def __post_init__(self):
        if not isinstance(self.plant,Parameters):raise ValueError('Explicit aggregate pneumatic plant required')
        for key in ('friction_coefficient','braking_radius_m','initial_charge_Pa'):
            v=getattr(self,key)
            if type(v) not in (int,float) or not math.isfinite(v) or v<0 or (key=='braking_radius_m' and v==0):raise ValueError('Physical brake port required')
        if self.friction_coefficient>1:raise ValueError('Bounded friction coefficient required')
        if not isinstance(self.piston_axis_local,tuple) or len(self.piston_axis_local)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in self.piston_axis_local) or abs(np.linalg.norm(self.piston_axis_local)-1)>1e-10:raise ValueError('Explicit unit piston axis required')


def aggregate(p,count):
    if type(count) is not int or not 1<=count<=4:raise ValueError('Bounded identical caliper count required')
    names=('dead_volume','piston_area','piston_mass','spring_preload','spring_stiffness','piston_damping','pad_stiffness','pad_damping','stop_stiffness','stop_damping','supply_area','vent_area','chamber_conductance')
    return replace(p,**{name:getattr(p,name)*count for name in names},parallel_flow_paths=p.parallel_flow_paths*count)
