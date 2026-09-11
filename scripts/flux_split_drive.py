"""Instantaneous shared-current independent-rotor clutch/brake force join.

Uses existing Coulomb mode selection, not an event integrator. Fixed housing
orientation, translating carrier and ideal ALE outlet remain provisional.
"""
import numpy as np
from scripts import ale_reel_drive as rigid,reduced_coulomb

Model=rigid.Model

class Transition(Exception):
    def __init__(self,reason,indices=()):self.reason=reason;self.indices=tuple(indices)


def initial(m,**kwargs):
    y=rigid.reel.initial(m.mechanical,**kwargs)
    # i, wm, independent wo, delta, bus, OCV, seven electrical heats,
    # clutch heat, brake heat, housing impulse.
    return np.r_[y,0.,0.,0.,0.,50.,50.,np.zeros(11)]


def evaluate(m,y,duty=0.,caps=(0.,0.),*,connected=True,isolated=False,dump=False,selected=None,event_probe=False,gradient_parts=None):
    size=14+6*m.mechanical.cells;y=np.asarray(y,dtype=float)
    if y.shape!=(size+17,) or not np.all(np.isfinite(y)) or min(y[size+6:size+15])<0 or y[size+16]<0 or type(duty) not in (float,int) or not -1<=duty<=1 or len(caps)!=2 or any(type(x) not in (float,int) or not np.isfinite(x) or x<0 for x in caps) or any(type(x) is not bool for x in (connected,isolated,dump)):raise ValueError('Complete split-drive state, capacities and switches')
    mechanical=y[:size];values=y[size:size+6];i,wm,wo,delta,bus,ocv=values;c=m.gear.circuit;winding=rigid.reel.geometry(m.mechanical,mechanical[6]);r=winding['radius']
    if not 0<bus<c.maximum_bus_voltage or not c.empty_voltage<=ocv<=c.full_voltage:raise ValueError('Physical electrical voltage domain')
    mass,a,source=rigid.geared.network(m.gear,duty,0.,connected=connected,dump=dump,isolated=isolated);force=a@values+source
    env=rigid.environment(m,mechanical)
    free,free_row=rigid.reel.evaluate(m.mechanical,mechanical,forces=env['forces'],gradient_parts=gradient_parts)
    effective=winding['effective_mass']
    metric=np.diag([effective,m.gear.output_inertia]);incidence=np.array([[-1/r,1/r],[1.,0.]])
    speeds=np.array([mechanical[7],wo]);free_acc=np.array([free[7],force[2]/m.gear.output_inertia])
    target=winding['radius_derivative']/r**2*mechanical[7]**2*np.array([-1.,1.])
    if selected is None:mode=reduced_coulomb.choose(metric,incidence,speeds,free_acc,target,np.asarray(caps))
    else:
        mobility=incidence.T@np.linalg.solve(metric,incidence);static=np.array([1e100 if event_probe and value==0 else cap for value,cap in zip(selected,caps)])
        mode=reduced_coulomb.modes.fixed_mode(mobility,incidence.T@free_acc-target,np.eye(2),np.ones(2),np.zeros((2,2)),static,np.asarray(caps),np.zeros(2),selected)
        if mode is None:raise Transition('capacity')
        relative=incidence.T@speeds;tol=64*np.finfo(float).eps*np.sum(abs(incidence),axis=0)*max(float(max(abs(speeds))),1e-30)
        reversed_ports=[i for i,value in enumerate(selected) if value in (-1,1) and value*relative[i]<-tol[i]]
        if reversed_ports and not event_probe:raise Transition('zero_slip',reversed_ports)
    friction=incidence@mode['forces'];dm,row=rigid.reel.evaluate(m.mechanical,mechanical,float(friction[0]),forces=env['forces'],gradient_parts=gradient_parts);force[2]+=friction[1];dc=force/np.diag(mass)
    slip=incidence.T@speeds;friction_heat=np.array([-force*speed if value in (-1,1) else 0. for force,speed,value in zip(mode['forces'],slip,mode['modes'])])
    if min(friction_heat)<-1e-10 and not event_probe:raise ValueError('Negative Coulomb power')
    if not event_probe:friction_heat=np.maximum(0.,friction_heat)
    ib=(ocv-bus)/c.battery_resistance if connected else 0.;rate=wm/m.gear.ratio-wo;torque=m.gear.mesh_stiffness*delta+m.gear.mesh_damping*rate
    heats=np.array([c.motor_resistance*i*i+c.viscous*wm*wm,0. if isolated else c.esc_resistance*i*i,c.battery_resistance*ib*ib,bus*bus/c.dump_resistance if dump else 0.,c.snubber_resistance*i*i if isolated else 0.,m.gear.mesh_damping*rate*rate,m.gear.output_viscous*wo*wo])
    housing=-c.kt*i+c.viscous*wm+m.gear.output_viscous*wo+torque*(1/m.gear.ratio-1)-mode['forces'][1]
    extra=.5*c.inductance*i*i+.5*c.inertia*wm*wm+.5*m.gear.output_inertia*wo*wo+.5*m.gear.mesh_stiffness*delta*delta+.5*c.bus_capacity*bus*bus+.5*c.chemical_capacity*(ocv*ocv-c.empty_voltage**2)
    power=float(values@mass@dc+sum(heats)+sum(friction_heat)+row['external_power']-env['power'])
    energy=float(row['energy']+extra+env['potential'])
    return np.r_[dm,dc,heats,friction_heat,housing,env['heat_rate']],dict(energy=energy,accounted=float(energy+sum(y[size+6:size+15])+y[size+16]),power_residual=power,modes=mode['modes'],port_forces=mode['forces'],slip=slip,numerical_energy_defect_rate=row['numerical_energy_defect_rate'],scope='Instantaneous split-rotor Coulomb join with optional pre-attached receiver; no capture or hardware capacity qualification')
