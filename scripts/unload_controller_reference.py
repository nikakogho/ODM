"""Parameter-derived smooth unloading policy, exact-state simulation only."""
from dataclasses import dataclass
import numpy as np
from scripts import motor_hold_reference as fixture


@dataclass(frozen=True)
class Policy:
    damping_ratio:float=.8
    current_bandwidth_multiple:float=10.
    minimum_ramp_s:float=.05
    ramp_natural_times:float=8.
    current_margin:float=1.1

    def __post_init__(self):
        if any(type(v) not in (int,float) or not np.isfinite(v) or v<=0 for v in vars(self).values()) or self.current_margin<1:raise ValueError('Positive finite policy parameters and current margin at least one')


def controls(model,initial_delta,initial_current,time,state,policy=Policy()):
    state=np.asarray(state,dtype=float)
    if state.shape!=(6,) or not np.all(np.isfinite(state)) or state[4]<=0 or any(not np.isfinite(v) for v in (initial_delta,initial_current,time)) or time<0 or initial_current==0:raise ValueError('Finite preloaded controller state, nonzero initial current and positive bus')
    c=model.circuit;n=model.ratio;k=model.mesh_stiffness;d=model.mesh_damping;natural=np.sqrt(k/(n*n*c.inertia));ramp=max(policy.minimum_ramp_s,policy.ramp_natural_times/natural);u=min(1.,max(0.,time/ramp))
    s=1-10*u**3+15*u**4-6*u**5;ds=-30*u*u+60*u**3-30*u**4;dds=-60*u+180*u*u-120*u**3;ddds=-60+360*u-360*u*u
    if time>=ramp:s=ds=dds=ddds=0.
    delta=initial_delta*s;omega=n*initial_delta*ds/ramp;accel=n*initial_delta*dds/ramp**2;jerk=n*initial_delta*ddds/ramp**3
    drag=c.viscous+d/n**2;nominal=(k*delta/n+drag*omega+c.inertia*accel)/c.kt;nominal_rate=(k*omega/n**2+drag*accel+c.inertia*jerk)/c.kt
    damping=max(0.,2*policy.damping_ratio*np.sqrt(c.inertia*k/n**2)-drag);target=nominal-damping*(state[1]-omega)/c.kt;limit=policy.current_margin*abs(initial_current);target=float(np.clip(target,-limit,limit));gain=max(0.,c.inductance*policy.current_bandwidth_multiple*natural-c.motor_resistance-c.esc_resistance)
    voltage=(c.motor_resistance+c.esc_resistance)*target+c.kt*state[1]+c.inductance*nominal_rate+gain*(target-state[0]);duty=float(np.clip(voltage/state[4],-1.,1.))
    return duty,dict(ramp_s=float(ramp),nominal_current=float(nominal),target_current=target,current_limit=limit,natural_frequency=float(natural))


def run(mesh_stiffness=1e5,dt_scale=1.):
    if type(dt_scale) not in (int,float) or not np.isfinite(dt_scale) or not 0<dt_scale<=2:raise ValueError('Bounded positive controller timestep scale')
    from dataclasses import replace
    joined,s,_,inputs=fixture.initial();m=replace(joined.gear,mesh_stiffness=mesh_stiffness);c=m.circuit;size=14+6*joined.mechanical.cells;y=np.asarray(s.physical[size:size+6]).copy();y[3]=inputs['required_output_torque_Nm']/mesh_stiffness;delta0=y[3];current0=y[0];omega=np.sqrt(mesh_stiffness/(m.ratio**2*c.inertia));dt=float(dt_scale*min(.001,1/(20*omega)));active=np.array([0,1,3,4,5]);clock=0.;quiet=0.;trace=[];heats=0.
    def energy(z):return .5*c.inductance*z[0]**2+.5*c.inertia*z[1]**2+.5*m.mesh_stiffness*z[3]**2+.5*c.bus_capacity*z[4]**2+.5*c.chemical_capacity*(z[5]**2-c.empty_voltage**2)
    before=energy(y);maximum=0.;peak_current=abs(y[0]);peak_brake=0.;min_ib=1e9;max_ib=-1e9
    while clock<1.5:
        duty,details=controls(m,delta0,current0,clock,y);mass,a,b=fixture.h.drive.rigid.geared.network(m,duty,0.,connected=True,dump=False,isolated=False);step=min(dt,1.5-clock);old=y.copy();sub=mass[np.ix_(active,active)]-step*a[np.ix_(active,active)]/2;increment=np.linalg.solve(sub,step*(a@y+b)[active]);y[active]+=increment;mid=(old+y)/2;ib=(mid[5]-mid[4])/c.battery_resistance
        heats+=step*((c.motor_resistance+c.esc_resistance)*mid[0]**2+c.viscous*mid[1]**2+c.battery_resistance*ib**2+m.mesh_damping*(mid[1]/m.ratio)**2);clock+=step;torque=m.mesh_stiffness*y[3]+m.mesh_damping*y[1]/m.ratio;peak_current=max(peak_current,abs(y[0]));peak_brake=max(peak_brake,abs(-inputs['required_output_torque_Nm']+torque));min_ib=min(min_ib,ib);max_ib=max(max_ib,ib);maximum=max(maximum,abs(energy(y)+heats-before))
        good=abs(y[0])<=1 and abs(y[1])<=1 and abs(torque)<=1;quiet=quiet+step if good else 0.
        trace.append(dict(time=clock,current=float(y[0]),motor_speed=float(y[1]),torque=float(torque),duty=duty,battery_current=float(ib)))
        if quiet>=.01:break
    return dict(passed=bool(quiet>=.01 and maximum<1e-6 and peak_current<=1.1*abs(current0) and peak_brake<=150 and min_ib>=-c.charge_limit and max_ib<=c.discharge_limit),final_state=y.tolist(),time=clock,quiet_time=quiet,max_energy_error=float(maximum),peak_current_A=float(peak_current),peak_brake_torque_Nm=float(peak_brake),battery_current_range_A=[float(min_ib),float(max_ib)],trace=trace,dt=dt,mesh_stiffness=mesh_stiffness,scope='Locked-output reduced policy reference; exact measurements and assumed parameters, no noisy-control or full-body qualification')
