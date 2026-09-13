"""Body-aware powered motion coupled to the nonlinear flux/current model."""
from dataclasses import replace,asdict
import time
import numpy as np
from scripts import motor_hold_reference as fixture,flux_continuation_contract as checkpoint
from scripts import body_motion_controller as controller


def run(duration=.3,dt=.0002,tolerance=1e-8,progress=None,stop_at=None,*,pause_at=None,resume=None):
    if any(type(x) not in (int,float) or not np.isfinite(x) or x<=0 for x in (duration,dt)) or duration>(.5 if stop_at is None else .8) or dt>.0002:raise ValueError('Bounded positive motion horizon and timestep')
    if stop_at is not None and (type(stop_at) not in (int,float) or not np.isfinite(stop_at) or stop_at<.2 or stop_at+.2>duration):raise ValueError('Complete bounded deceleration profile required')
    if type(tolerance) not in (int,float) or not np.isfinite(tolerance) or not 1e-12<=tolerance<=1e-3:raise ValueError('Bounded solver tolerance')
    if pause_at is not None and (type(pause_at) not in (int,float) or not np.isfinite(pause_at) or not 0<pause_at<=duration):raise ValueError('Pause within declared motion horizon')
    from scripts import body_motion_restart as restart
    if resume is not None:
        model,state,energy,commands,numerics,event_tolerance,policy,maximum=restart.unpack(resume)
        if (duration,dt,tolerance,stop_at)!=(policy['duration'],policy['dt'],numerics['tolerance'],policy['stop_at']):raise ValueError('Resume must preserve motion policy and numerical controls')
        return _continue(model,state,energy,commands,numerics['tolerance'],policy,maximum,pause_at,progress)
    m,s,_,inputs=fixture.initial();m=replace(m,gear=replace(m.gear,mesh_stiffness=1e5));y=np.asarray(s.physical).copy();size=14+6*m.mechanical.cells;y[size+3]=inputs['required_output_torque_Nm']/m.gear.mesh_stiffness;s=replace(s,physical=tuple(y));energy=fixture.h.accounted(m,s);c=m.gear.circuit;n=m.gear.ratio;geo=fixture.h.drive.rigid.reel.geometry(m.mechanical,y[6]);r0=geo['radius'];support=-inputs['required_output_torque_Nm']/r0;kc=m.mechanical.material.ea/y[6];ke=m.environment.stiffness;stiffness=kc*ke/(kc+ke);damping=m.environment.damping*(kc/(kc+ke))**2;body=m.mechanical.dry_mass+m.mechanical.material.density*(m.mechanical.total_length-.5*y[6]);winch=geo['effective_mass']+(m.gear.output_inertia+n*n*c.inertia)/r0**2;p=controller.Parameters(*map(float,(body,winch,stiffness,damping)));gain=controller.gain(p);commands=[];trace=[];started=time.perf_counter();maximum=0.
    policy=dict(duration=duration,dt=dt,stop_at=stop_at,parameters=asdict(p),gain=gain.tolist(),support=float(support))
    return _continue(m,s,energy,commands,tolerance,policy,maximum,pause_at,progress)


def _continue(m,s,energy,commands,tolerance,policy,maximum,pause_at,progress):
    from scripts import body_motion_restart as restart
    duration=policy['duration'];dt=policy['dt'];stop_at=policy['stop_at'];p=controller.Parameters(**policy['parameters']);gain=np.asarray(policy['gain']);support=policy['support'];c=m.gear.circuit;n=m.gear.ratio;size=14+6*m.mechanical.cells;trace=[];started=time.perf_counter()
    end=duration if pause_at is None else pause_at
    if end<=s.time:raise ValueError('Continuation must advance physical time')
    # Pauses only at controller boundaries: adding an off-grid integration cut
    # would change both the solver partition and the held command schedule.
    tick=len(commands)
    if end!=duration and abs(end/dt-round(end/dt))>1e-9:raise ValueError('Pause must be on the fixed controller grid')
    while s.time<end:
        if time.perf_counter()-started>(900 if stop_at is None else 1800) or len(commands)>=(7000 if stop_at is None else 9000):raise RuntimeError('Declared body retrieval runtime/command budget')
        y=np.asarray(s.physical);r=fixture.h.drive.rigid.reel.geometry(m.mechanical,y[6])['radius'];observed=np.array([1-y[6],-y[7],y[1],y[4]]);extra,reference=controller.command(p,gain,s.time,observed,stop_at=stop_at);target=-r*(support+extra)/(n*c.kt);damper=max(0.,2*.8*np.sqrt(c.inertia*m.gear.mesh_stiffness/n**2)-c.viscous-m.gear.mesh_damping/n**2);target-=damper*(y[size+1]-n*y[size+2])/c.kt;target=float(np.clip(target,-120.,120.));voltage=(c.motor_resistance+c.esc_resistance)*target+c.kt*y[size+1]+.1*(target-y[size]);duty=float(np.clip(voltage/y[size+4],-1.,1.));command=dict(time=s.time,duty=duty,clutch_capacity=1000.,brake_capacity=0.,connected=True,isolated=False,dump=False);commands.append(command)
        tick+=1;boundary=min(tick*dt,end)
        s,_=checkpoint.hybrid.advance(m,s,float(boundary-s.time),tolerance=tolerance,**{k:v for k,v in command.items() if k!='time'});y=np.asarray(s.physical);error=fixture.h.accounted(m,s)-energy;maximum=max(maximum,abs(error));reference=(controller.reference(p,s.time) if stop_at is None else controller.stopping_reference(p,s.time,stop_at))[0];row=dict(time=s.time,body_height=float(y[1]),body_vertical_speed=float(y[4]),reference_height=float(reference[2]),reference_speed=float(reference[3]),paid_length=float(y[6]),payout_speed=float(y[7]),current=float(y[size]),motor_speed=float(y[size+1]),bus=float(y[size+4]),battery_current=float((y[size+5]-y[size+4])/c.battery_resistance),target_current=target,duty=duty,energy_error=float(error),modes=s.modes);trace.append(row)
        if progress is not None:progress(row)
    physical=checkpoint.pack(m,s,energy,commands,tolerance=tolerance)
    return dict(checkpoint=physical,session=restart.pack(physical,policy,maximum),trace=trace,commands=commands,controller=asdict(p),gain=gain.tolist(),max_energy_error=maximum,duration=duration,dt=dt,tolerance=tolerance,stop_at=stop_at,elapsed_s=time.perf_counter()-started,scope='Body-aware exact-state control, preloaded translating 160 kg reference, 0.2 s ramp to 0.1 m/s; optional delayed negative ramp for powered stopping. Assumed parameters and 120 A command clamp, not hardware rating, noisy controller, brake handover or full rotating/harness qualification. Trace contains this invocation only; session retains physical history, original energy and controller policy.')
