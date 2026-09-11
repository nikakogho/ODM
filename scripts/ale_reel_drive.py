"""Actual-current geared circuit rigidly joined to the translating ALE reel.

Uses the existing R08 network. Gear output inertia is added exactly once to
the reel coordinate. Fixed housing orientation; no switch events or clutch.
"""
from dataclasses import dataclass,field,replace
import numpy as np
from scripts import ale_flux_reel as reel
from scripts import flux_anchor_environment as environment_port
from simulation.src.odm_sim import r08_geared_circuit as geared


@dataclass(frozen=True)
class Model:
    mechanical:reel.Model=field(default_factory=reel.Model)
    gear:geared.Model=field(default_factory=geared.Model)
    environment:environment_port.Environment|None=None

    def __post_init__(self):
        if not isinstance(self.mechanical,reel.Model) or not isinstance(self.gear,geared.Model):raise ValueError('Explicit mechanical and geared-current models')
        if self.environment is not None and not isinstance(self.environment,environment_port.Environment):raise ValueError('Explicit optional receiver')

    @property
    def effective(self):return replace(self.mechanical,dry_inertia=self.mechanical.dry_inertia+self.gear.output_inertia)


def initial(m,**kwargs):
    y=reel.initial(m.effective,**kwargs)
    # current, motor speed, mesh deflection, bus, OCV, seven heats, housing impulse.
    return np.r_[y,0.,0.,0.,50.,50.,np.zeros(9)]


def environment(m,y):
    return environment_port.evaluate(m.environment,y) if m.environment is not None else dict(forces=np.zeros((2,3)),potential=0.,heat_rate=0.,power=0.)


def environment_step_limit(m):
    if m.environment is None:return float('inf')
    return min(.05*np.sqrt(m.mechanical.hook_mass/m.environment.stiffness),.05*m.mechanical.hook_mass/m.environment.damping if m.environment.damping else float('inf'))


def evaluate(m,y,duty=0.,*,connected=True,isolated=False,dump=False):
    size=14+6*m.mechanical.cells;y=np.asarray(y,dtype=float)
    if y.shape!=(size+14,) or not np.all(np.isfinite(y)) or type(duty) not in (float,int) or not -1<=duty<=1 or any(type(v) is not bool for v in (connected,isolated,dump)):raise ValueError('Complete finite joined current state and switches')
    mechanical=y[:size];i,wm,delta,bus,ocv=y[size:size+5];c=m.gear.circuit
    if min(y[size+5:size+12])<0 or y[size+13]<0:raise ValueError('Nonnegative physical heat ledgers')
    if not 0<bus<c.maximum_bus_voltage or not c.empty_voltage<=ocv<=c.full_voltage:raise ValueError('Physical electrical voltage domain')
    radius=reel.geometry(m.mechanical,mechanical[6])['radius'];wo=mechanical[7]/radius;state=np.array([i,wm,wo,delta,bus,ocv]);mass,a,source=geared.network(m.gear,duty,0.,connected=connected,dump=dump,isolated=isolated);force=a@state+source
    env=environment(m,mechanical)
    dm,row=reel.evaluate(m.effective,mechanical,float(force[2]/radius),forces=env['forces']);electrical=(force/np.diag(mass))[[0,1,3,4,5]]
    ib=(ocv-bus)/c.battery_resistance if connected else 0.;rate=wm/m.gear.ratio-wo;torque=m.gear.mesh_stiffness*delta+m.gear.mesh_damping*rate
    heats=np.array([c.motor_resistance*i*i+c.viscous*wm*wm,0. if isolated else c.esc_resistance*i*i,c.battery_resistance*ib*ib,bus*bus/c.dump_resistance if dump else 0.,c.snubber_resistance*i*i if isolated else 0.,m.gear.mesh_damping*rate*rate,m.gear.output_viscous*wo*wo])
    housing=-c.kt*i+c.viscous*wm+m.gear.output_viscous*wo+torque*(1/m.gear.ratio-1)
    extra=.5*c.inductance*i*i+.5*c.inertia*wm*wm+.5*m.gear.mesh_stiffness*delta*delta+.5*c.bus_capacity*bus*bus+.5*c.chemical_capacity*(ocv*ocv-c.empty_voltage**2)
    electrical_rate=float(np.array([c.inductance*i,c.inertia*wm,m.gear.mesh_stiffness*delta,c.bus_capacity*bus,c.chemical_capacity*ocv])@electrical)
    power_residual=electrical_rate+sum(heats)+row['external_power']-env['power']
    energy=float(row['energy']+extra+env['potential'])
    return np.r_[dm,electrical,heats,housing,env['heat_rate']],dict(energy=energy,accounted=float(energy+sum(y[size+5:size+12])+y[size+13]),power_residual=float(power_residual),numerical_energy_defect_rate=row['numerical_energy_defect_rate'],momentum=row['momentum'],closure=row['closure'],actual_current=float(i),mesh_torque=float(torque),scope='Actual R08 current/gear with rigid reel coupling and fixed housing orientation. Optional pre-attached receiver; no capture or BMS event qualification.')
