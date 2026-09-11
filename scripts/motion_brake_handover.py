"""Continue a stopped motion checkpoint into motor-to-brake handover."""
from dataclasses import asdict
import time
import numpy as np
from scripts import flux_continuation_contract as checkpoint,artifact_json
from scripts import motor_hold_reference as fixture,unload_controller_reference as controller
from scripts import transfer_observation_guard as guard


def actual_motion_quiet(physical):
    y=np.asarray(physical,dtype=float)
    if y.ndim!=1 or len(y)<14 or not np.isfinite(y).all():raise ValueError('Finite complete physical state required')
    return bool(np.linalg.norm(y[3:6])<.005 and abs(y[7])<.005)


def require_quiet_history(rows,end_time,window=.1,limit=.005):
    if not rows or not np.isfinite(end_time):raise ValueError('Stopped motion history required')
    times=np.array([r['time'] for r in rows],dtype=float)
    if not np.isfinite(times).all() or np.any(np.diff(times)<=0) or abs(times[-1]-end_time)>1e-12:raise ValueError('Ordered history ending at checkpoint required')
    indices=np.flatnonzero(times>=end_time-window-1e-12)
    if len(indices)<2 or times[indices[0]]>end_time-window+.0002+1e-12 or np.max(np.diff(times[indices]))>.0002+1e-12:raise ValueError('Dense complete quiet window required')
    for i in indices:
        values=np.asarray([rows[i]['body_vertical_speed'],rows[i]['payout_speed']],dtype=float)
        if not np.isfinite(values).all() or np.any(abs(values)>=limit):raise ValueError('Body and reel must both be quiet before handover')


def run(source,dt_scale=1.,progress=None):
    if type(dt_scale) not in (int,float) or not np.isfinite(dt_scale) or not 0<dt_scale<=1:raise ValueError('Bounded positive handover step scale')
    m,s,energy,commands,numerics,event_tolerance=checkpoint.unpack(artifact_json.dumps(source['checkpoint']))
    require_quiet_history(source['trace'],s.time)
    y=np.asarray(s.physical);size=14+6*m.mechanical.cells
    if s.modes!=(0,2) or not actual_motion_quiet(y):raise ValueError('Actual checkpoint must be stopped with clutch connected and brake disabled')
    start=s.time;initial_physical=s.physical;commands=list(commands);trace=[];began=time.perf_counter();maximum=abs(fixture.h.accounted(m,s)-energy)
    natural=np.sqrt(m.gear.mesh_stiffness/(m.gear.ratio**2*m.gear.circuit.inertia));dt=float(dt_scale*min(.001,1/(20*natural)))
    gp=guard.Parameters();gs=guard.State();ready=False
    def step(duration,duty,clutch):
        nonlocal s,maximum
        if len(commands)>=9900 or time.perf_counter()-began>900:raise RuntimeError('Declared handover budget')
        cmd=dict(time=s.time,duty=float(duty),clutch_capacity=clutch,brake_capacity=150.,connected=True,isolated=False,dump=False)
        commands.append(cmd);s,_=checkpoint.hybrid.advance(m,s,duration,**{k:v for k,v in cmd.items() if k!='time'},**numerics,event_tolerance=event_tolerance)
        y=np.asarray(s.physical);torque=m.gear.mesh_stiffness*y[size+3]+m.gear.mesh_damping*(y[size+1]/m.gear.ratio-y[size+2]);error=fixture.h.accounted(m,s)-energy;maximum=max(maximum,abs(error));c=m.gear.circuit
        row=dict(time=s.time,body_height=float(y[1]),body_vertical_speed=float(y[4]),body_speed=float(np.linalg.norm(y[3:6])),paid_length=float(y[6]),payout_speed=float(y[7]),current=float(y[size]),motor_speed=float(y[size+1]),gear_torque=float(torque),bus=float(y[size+4]),battery_current=float((y[size+5]-y[size+4])/c.battery_resistance),modes=s.modes,energy_error=float(error));trace.append(row)
        if progress:progress(row)
    step(.001,commands[-1]['duty'],1000.)
    y=np.asarray(s.physical);delta0=float(y[size+3]);current0=float(y[size]);unload_start=s.time
    while s.time-unload_start<.2:
        duty,_=controller.controls(m.gear,delta0,current0,s.time-unload_start,np.asarray(s.physical[size:size+6]));step(dt,duty,1000.);row=trace[-1]
        obs=guard.Observation(s.time,row['current'],row['motor_speed'],row['gear_torque'],0.,0.,0.)
        body_quiet=actual_motion_quiet(s.physical)
        gs,decision=guard.update(gp,gs,time=s.time,observation=obs,brake_confirmed=s.modes[1]==0 and body_quiet)
        row.update(observation=asdict(obs),body_quiet=body_quiet,disconnect_decision=decision)
        if decision['allow_disconnect']:ready=True;break
    release_time=s.time if ready else None
    if ready:
        # Dense observations for a further 20 ms, not one final endpoint.
        hold_end=s.time+.02
        while s.time<hold_end:step(min(.0002,hold_end-s.time),0.,0.)
    return dict(ready_to_disconnect=ready,release_time=release_time,start_time=start,initial_physical=initial_physical,checkpoint=checkpoint.pack(m,s,energy,commands,**numerics,event_tolerance=event_tolerance),trace=trace,commands=commands,max_energy_error=maximum,elapsed_s=time.perf_counter()-began,dt=dt,scope='Exact stopped-state continuation into a 150 Nm assumed brake and exact-state guarded motor unloading; no physical ratings or noisy-control qualification.')
