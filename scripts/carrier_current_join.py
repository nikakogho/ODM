"""Actual-current circuit and instantaneous Coulomb ports on rotating ALE body.

No time/event integrator: selecting a mode at one state is not a valid method
for stepping through lock/release events. Rotor inertia belongs to mechanics.
"""
from dataclasses import dataclass
import numpy as np
from scripts import carrier_cable_join as cable, reduced_coulomb
from simulation.src.odm_sim import r08_geared_circuit as geared


@dataclass(frozen=True)
class Model:
    mechanical: cable.Model
    gear: geared.Model

    def __post_init__(self):
        if not isinstance(self.mechanical,cable.Model) or not isinstance(self.gear,geared.Model):
            raise ValueError('Explicit rotating cable and geared circuit')
        c=self.mechanical.carrier
        if c.motor_axial_inertia!=self.gear.circuit.inertia or c.gear_axial_inertia!=self.gear.output_inertia:
            raise ValueError('Rotor inertia must have one matching mechanical owner')


def initial(m,**kwargs):
    # Mechanical state; actual current, bus, chemical OCV; seven electrical
    # and two independent clutch/brake physical heat ledgers.
    return np.r_[cable.initial(m.mechanical,**kwargs),0.,50.,50.,np.zeros(9)]


def evaluate(m,state,duty=0.,caps=(0.,0.),*,connected=True,isolated=False,dump=False,active=None,gradient_parts=None):
    size=24+6*m.mechanical.cells;y=np.asarray(state,dtype=float);c=m.gear.circuit
    if y.shape!=(size+12,) or not np.all(np.isfinite(y)) or np.any(y[size+3:]<0):
        raise ValueError('Complete finite state with nonnegative heat')
    if type(duty) not in (int,float) or not np.isfinite(duty) or not -1<=duty<=1 or any(type(x) is not bool for x in (connected,isolated,dump)):
        raise ValueError('Finite bounded duty and explicit topology')
    if len(caps)!=2 or any(type(x) not in (float,int) or not np.isfinite(x) or x<0 for x in caps):
        raise ValueError('Two finite nonnegative capacities')
    mechanical=y[:size];q,v=mechanical[:9],mechanical[9:18];current,bus,ocv=y[size:size+3]
    if not 0<bus<c.maximum_bus_voltage or not c.empty_voltage<=ocv<=c.full_voltage:
        raise ValueError('Physical electrical voltage domain')
    delta=q[7]/m.gear.ratio-q[8];rate=v[7]/m.gear.ratio-v[8]
    values=np.array([current,v[7],v[8],delta,bus,ocv])
    mass,a,source=geared.network(m.gear,duty,0.,connected=connected,isolated=isolated,dump=dump)
    force=a@values+source;electrical=(force/np.diag(mass))[[0,4,5]]
    extra=np.zeros(9);extra[7:]=force[1:3]
    free,row=cable.evaluate(m.mechanical,mechanical,drive=extra,active=active,gradient_parts=gradient_parts)
    matrix=cable.carrier.mass(m.mechanical.carrier,q)
    radius=cable.carrier.geometry(m.mechanical.carrier,q[6])[0]
    alpha=m.mechanical.carrier.diameter**2/(4*m.mechanical.carrier.width*m.mechanical.carrier.packing)
    radius_derivative=-alpha/(2*radius)
    incidence=np.zeros((9,2));incidence[6]=[-1/radius,1/radius];incidence[8,0]=1.
    target=radius_derivative/radius**2*v[6]**2*np.array([-1.,1.])
    indices=np.arange(9) if active is None else np.asarray(active)
    mode=reduced_coulomb.choose(matrix[np.ix_(indices,indices)],incidence[indices],v[indices],free[9:18][indices],target,np.asarray(caps))
    slip=incidence.T@v;friction=incidence@mode['forces'];extra+=friction
    # The instantaneous cable state is unchanged by an added generalized force.
    # Add its exact mass-matrix response, including housing reaction, without
    # evaluating the whole cable a second time.
    dm=free.copy();dm[9+indices]+=np.linalg.solve(matrix[np.ix_(indices,indices)],friction[indices])
    row=dict(row,external_power=row['external_power']+float(friction@v))
    friction_heat=np.array([-f*s if mode_id in (-1,1) else 0. for f,s,mode_id in zip(mode['forces'],slip,mode['modes'])])
    if min(friction_heat)<-1e-10:raise ValueError('Negative physical friction dissipation')
    friction_heat=np.maximum(friction_heat,0.)
    ib=(ocv-bus)/c.battery_resistance if connected else 0.
    heats=np.array([c.motor_resistance*current**2+c.viscous*v[7]**2,
        0. if isolated else c.esc_resistance*current**2,c.battery_resistance*ib**2,
        bus**2/c.dump_resistance if dump else 0.,c.snubber_resistance*current**2 if isolated else 0.,
        m.gear.mesh_damping*rate**2,m.gear.output_viscous*v[8]**2,*friction_heat])
    stored=.5*c.inductance*current**2+.5*c.bus_capacity*bus**2+.5*c.chemical_capacity*(ocv**2-c.empty_voltage**2)+.5*m.gear.mesh_stiffness*delta**2
    electric_rate=float(np.array([c.inductance*current,c.bus_capacity*bus,c.chemical_capacity*ocv])@electrical+m.gear.mesh_stiffness*delta*rate)
    return np.r_[dm,electrical,heats],dict(row,energy=float(row['energy']+stored),accounted=float(row['energy']+stored+sum(y[size+3:])),
        current=float(current),mesh_torque=float(m.gear.mesh_stiffness*delta+m.gear.mesh_damping*rate),modes=mode['modes'],
        slip=slip,port_forces=mode['forces'],power_residual=float(row['external_power']+electric_rate+sum(heats)),
        scope='Instantaneous rotating actual-current/Coulomb join, not a hybrid event integrator or qualified full-travel model')
