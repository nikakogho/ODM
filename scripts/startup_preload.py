"""Simulation-only preload from a source-bound, actual brake-held endpoint."""
import math
import time
import numpy as np
from scripts import flux_continuation_contract as cp,artifact_json
from scripts import motor_hold_reference as fixture


def controls(gear,delta0,target_delta,elapsed,state,current_limit=120.):
    y=np.asarray(state,dtype=float)
    if y.shape!=(6,) or not np.isfinite(y).all() or y[4]<=0 or any(type(x) not in (int,float) or not math.isfinite(x) for x in (delta0,target_delta,elapsed,current_limit)) or elapsed<0 or not 0<current_limit<=120:raise ValueError('Finite bounded preload inputs')
    c=gear.circuit;n=gear.ratio;k=gear.mesh_stiffness;d=gear.mesh_damping
    natural=np.sqrt(k/(n*n*c.inertia));ramp=max(.05,8/natural);u=min(1.,elapsed/ramp)
    q=10*u**3-15*u**4+6*u**5;dq=30*u*u-60*u**3+30*u**4;ddq=60*u-180*u*u+120*u**3;dddq=60-360*u+360*u*u
    if elapsed>=ramp:dq=ddq=dddq=0.
    change=target_delta-delta0;delta=delta0+change*q;omega=n*change*dq/ramp;accel=n*change*ddq/ramp**2;jerk=n*change*dddq/ramp**3
    drag=c.viscous+d/n**2;nominal=(k*delta/n+drag*omega+c.inertia*accel)/c.kt
    nominal_rate=(k*omega/n**2+drag*accel+c.inertia*jerk)/c.kt
    damping=max(0.,1.6*np.sqrt(c.inertia*k/n**2)-drag)
    target=float(np.clip(nominal-damping*(y[1]-omega)/c.kt,-current_limit,current_limit))
    gain=max(0.,c.inductance*10*natural-c.motor_resistance-c.esc_resistance)
    voltage=(c.motor_resistance+c.esc_resistance)*target+c.kt*y[1]+c.inductance*nominal_rate+gain*(target-y[0])
    return float(np.clip(voltage/y[4],-1.,1.)),float(ramp)


def release_candidate(*,modes,brake_reaction,motor_speed,body_speed,payout_speed,current,current_target):
    values=(brake_reaction,motor_speed,body_speed,payout_speed,current,current_target)
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in values):raise ValueError('Finite actual preload observations')
    return bool(modes==(0,0) and abs(brake_reaction)<1. and abs(motor_speed)<1. and 0<=body_speed<.005 and abs(payout_speed)<.005 and abs(current-current_target)<1.)


def run(source=None,*,dt_scale=1.,current_limit=120.,progress=None,pause_after_steps=None,resume=None):
    from scripts import startup_session as session
    if pause_after_steps is not None and (type(pause_after_steps) is not int or not 1<=pause_after_steps<=16000):raise ValueError('Positive bounded completed-step pause')
    if type(dt_scale) not in (int,float) or not math.isfinite(dt_scale) or not 0<dt_scale<=1 or type(current_limit) not in (int,float) or not math.isfinite(current_limit) or not 0<current_limit<=120:raise ValueError('Bounded startup settings')
    if resume is not None:
        if source is not None:raise ValueError('Resume or new physical input, not both')
        m,s,energy,commands,numerics,etol,q=session.unpack(resume)
        if (dt_scale,current_limit)!=(q['dt_scale'],q['current_limit']):raise ValueError('Preserve startup policy on resume')
        return _continue(m,s,energy,commands,numerics,etol,q,pause_after_steps,progress)
    m,s,energy,commands,numerics,etol=cp.unpack(artifact_json.dumps(source['checkpoint']))
    initial=s.physical;start=s.time;size=14+6*m.mechanical.cells;y=np.asarray(initial)
    if s.modes!=(2,0) or np.linalg.norm(y[3:6])>=.005 or abs(y[7])>=.005 or abs(y[size])>=1 or abs(y[size+1])>=1:raise ValueError('Actual quiet, unloaded, brake-only endpoint required')
    reaction=float(fixture.h.drive.evaluate(m,y,0.,(0.,150.))[1]['port_forces'][1])
    delta0=float(y[size+3]);target_delta=reaction/m.gear.mesh_stiffness;c=m.gear.circuit;n=m.gear.ratio
    current_target=float(reaction/(n*c.kt));natural=np.sqrt(m.gear.mesh_stiffness/(n*n*c.inertia));dt=float(dt_scale*min(.0002,1/(20*natural)))
    commands=list(commands);trace=[];quiet_since=None;release_time=None;maximum=abs(fixture.h.accounted(m,s)-energy);began=time.perf_counter()
    _,ramp=controls(m.gear,delta0,target_delta,0.,y[size:size+6],current_limit)
    end=start+ramp+.03;hold_end=None
    q=dict(initial_physical=list(initial),start=start,reaction=reaction,delta0=delta0,target_delta=target_delta,current_target=current_target,dt=dt,dt_scale=dt_scale,current_limit=current_limit,ramp=ramp,end=end,hold_end=hold_end,quiet_since=quiet_since,release_time=release_time,maximum=maximum,steps=0,initial_commands=len(commands),phase='preload')
    return _continue(m,s,energy,commands,numerics,etol,q,pause_after_steps,progress)


def _continue(m,s,energy,commands,numerics,etol,q,pause_after_steps,progress):
    from scripts import startup_session as session
    initial=q['initial_physical'];start=q['start'];reaction=q['reaction'];delta0=q['delta0'];target_delta=q['target_delta'];current_target=q['current_target'];dt=q['dt'];current_limit=q['current_limit'];ramp=q['ramp'];end=q['end'];hold_end=q['hold_end'];quiet_since=q['quiet_since'];release_time=q['release_time'];maximum=q['maximum']
    if q['phase'] in ('complete','refused'):raise ValueError('Terminal startup session cannot continue')
    size=14+6*m.mechanical.cells;c=m.gear.circuit;commands=list(commands);trace=[];began=time.perf_counter()
    while s.time<(end if hold_end is None else hold_end):
        if time.perf_counter()-began>900 or len(commands)>=16000:raise RuntimeError('Declared startup runtime/history budget')
        duty,_=controls(m.gear,delta0,target_delta,float(s.time-start),np.asarray(s.physical[size:size+6]),current_limit)
        brake=150. if release_time is None else 0.
        command=dict(time=s.time,duty=duty,clutch_capacity=1000.,brake_capacity=brake,connected=True,isolated=False,dump=False)
        commands.append(command);duration=float(min(dt,(end if hold_end is None else hold_end)-s.time))
        s,_=cp.hybrid.advance(m,s,duration,**{k:v for k,v in command.items() if k!='time'},**numerics,event_tolerance=etol)
        y=np.asarray(s.physical);observed=fixture.h.drive.evaluate(m,y,duty,(1000.,brake))[1]
        error=fixture.h.accounted(m,s)-energy;maximum=max(maximum,abs(error))
        row=dict(time=s.time,brake_reaction=float(observed['port_forces'][1]),motor_speed=float(y[size+1]),body_speed=float(np.linalg.norm(y[3:6])),payout_speed=float(y[7]),current=float(y[size]),current_target=current_target,modes=s.modes,body_height=float(y[1]),paid_length=float(y[6]),bus=float(y[size+4]),battery_current=float((y[size+5]-y[size+4])/c.battery_resistance),energy_error=float(error),brake_capacity=brake)
        candidate=release_time is None and s.time-start>=ramp and release_candidate(**{k:row[k] for k in ('modes','brake_reaction','motor_speed','body_speed','payout_speed','current','current_target')})
        if release_time is None:
            quiet_since=(s.time if quiet_since is None else quiet_since) if candidate else None
            if quiet_since is not None and s.time-quiet_since>=.01:release_time=s.time;hold_end=s.time+.02
        row.update(candidate=candidate,quiet_since=quiet_since);trace.append(row)
        if progress:progress(row)
        if pause_after_steps is not None and len(trace)>=pause_after_steps:break
    terminal=s.time>=(end if hold_end is None else hold_end)
    phase=('complete' if release_time is not None else 'refused') if terminal else ('motor_hold' if release_time is not None else 'preload')
    q={**q,'hold_end':hold_end,'quiet_since':quiet_since,'release_time':release_time,'maximum':maximum,'steps':q['steps']+len(trace),'phase':phase}
    physical=cp.pack(m,s,energy,commands,**numerics,event_tolerance=etol)
    return dict(checkpoint=physical,session=session.pack(physical,q),initial_physical=initial,start_time=start,release_time=release_time,ready_to_release=release_time is not None,initial_brake_reaction=reaction,current_limit=current_limit,dt=dt,trace=trace,max_energy_error=maximum,elapsed_s=time.perf_counter()-began,scope='Actual brake-held endpoint, exact-state preload and sampled 10 ms release guard; assumed 150 Nm brake and 120 A ceiling. Twenty ms motor-only observation, no noisy sensors, actuator dynamics, motion restart or hardware qualification. Startup-only supervisor is restartable at completed command boundaries; trace is this invocation only.')
