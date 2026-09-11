"""Simulation-only motor-to-brake transfer; exact-state policy, not hardware control."""
from dataclasses import replace
import time
import numpy as np
from scripts import motor_hold_reference as fixture,flux_continuation_contract as checkpoint
from scripts import unload_controller_reference as controller
from scripts import transfer_observation_guard as guard


def run(mesh_stiffness=1e5,tolerance=1e-8):
    model,state,duty,inputs=fixture.initial(16.);model=replace(model,gear=replace(model.gear,mesh_stiffness=mesh_stiffness));physical=np.array(state.physical);size=14+6*model.mechanical.cells;physical[size+3]=inputs['required_output_torque_Nm']/mesh_stiffness;state=replace(state,physical=tuple(physical));reference=fixture.h.accounted(model,state);maximum=0.;trace=[];commands=[]
    def command(duty,clutch):
        row=dict(time=state.time,duty=duty,clutch_capacity=clutch,brake_capacity=150.,connected=True,isolated=False,dump=False);commands.append(row);return {key:value for key,value in row.items() if key!='time'}
    def advance(duration,settings):
        nonlocal state,maximum
        state,report=checkpoint.hybrid.advance(model,state,duration,tolerance=tolerance,**settings);error=fixture.h.accounted(model,state)-reference;maximum=max(maximum,abs(error));y=state.physical;torque=model.gear.mesh_stiffness*y[size+3]+model.gear.mesh_damping*(y[size+1]/model.gear.ratio-y[size+2]);trace.append(dict(time=state.time,modes=state.modes,current=y[size],motor_speed=y[size+1],gear_torque=torque,payout=y[6]-1.,body_displacement=float(np.linalg.norm(y[:3])),energy_error=error))
    advance(.001,command(duty,1000.));settings=command(0.,1000.);ready=False
    for _ in range(50):
        advance(.01,settings);row=trace[-1]
        if abs(row['current'])<=1. and abs(row['motor_speed'])<=1. and abs(row['gear_torque'])<=1.:ready=True;break
    if ready:advance(.01,command(0.,0.))
    doc=checkpoint.pack(model,state,reference,commands,tolerance=tolerance)
    return dict(ready_to_disconnect=ready,checkpoint=doc,trace=trace,max_sampled_energy_error=maximum,commands=commands,mesh_stiffness=mesh_stiffness,tolerance=tolerance,scope='Exact-state simulated transfer: engage brake, command active zero duty while clutch stays engaged, wait for current/speed/torque thresholds, then disconnect clutch. Provisional stiffness and thresholds; not a hardware procedure, noisy-sensor controller or power-loss simulation.')


def run_controlled(mesh_stiffness=1e5,tolerance=1e-8,dt_scale=1.,progress=None,observation_errors=(0.,0.,0.)):
    from dataclasses import asdict
    if not isinstance(observation_errors,tuple) or len(observation_errors)!=3 or any(type(x) not in (int,float) or not np.isfinite(x) or x<0 for x in observation_errors):raise ValueError('Three explicit nonnegative observation error bounds')
    began=time.perf_counter()
    guard_state=guard.State();guard_parameters=guard.Parameters()
    model,state,duty,inputs=fixture.initial();model=replace(model,gear=replace(model.gear,mesh_stiffness=mesh_stiffness));y=np.array(state.physical);size=14+6*model.mechanical.cells;y[size+3]=inputs['required_output_torque_Nm']/mesh_stiffness;state=replace(state,physical=tuple(y));reference=fixture.h.accounted(model,state);delta0=y[size+3];current0=y[size];natural=np.sqrt(mesh_stiffness/(model.gear.ratio**2*model.gear.circuit.inertia));dt=float(dt_scale*min(.001,1/(20*natural)));commands=[];trace=[];quiet=0.;maximum=0.;ready=False
    if type(dt_scale) not in (int,float) or not np.isfinite(dt_scale) or not 0<dt_scale<=2:raise ValueError('Bounded positive controller step scale')
    def step(duration,duty,clutch):
        nonlocal state,maximum
        if len(commands)>=9000 or time.perf_counter()-began>900:raise RuntimeError('Declared 9000-command / 900-second transfer budget')
        command=dict(time=state.time,duty=duty,clutch_capacity=clutch,brake_capacity=150.,connected=True,isolated=False,dump=False);commands.append(command);settings={k:v for k,v in command.items() if k!='time'};state,report=checkpoint.hybrid.advance(model,state,duration,tolerance=tolerance,**settings);y=state.physical;torque=mesh_stiffness*y[size+3]+model.gear.mesh_damping*(y[size+1]/model.gear.ratio-y[size+2]);error=fixture.h.accounted(model,state)-reference;maximum=max(maximum,abs(error));row=dict(time=state.time,current=float(y[size]),motor_speed=float(y[size+1]),gear_torque=float(torque),payout=float(y[6]-1.),body_displacement=float(np.linalg.norm(y[:3])),energy_error=error,modes=state.modes,duty=duty);trace.append(row)
        if progress is not None:progress(row)
    step(.001,duty,1000.);start=state.time
    while state.time-start<1.5:
        duty,_=controller.controls(model.gear,delta0,current0,state.time-start,np.asarray(state.physical[size:size+6]));step(dt,duty,1000.);row=trace[-1]
        actual=np.array((row['current'],row['motor_speed'],row['gear_torque']));measured=actual+np.asarray(observation_errors)*np.sin(2*np.pi*1200*state.time+np.arange(3))
        observation=guard.Observation(state.time,*map(float,measured),*observation_errors)
        guard_state,decision=guard.update(guard_parameters,guard_state,time=state.time,observation=observation,brake_confirmed=state.modes[1]==0)
        row['observation']=asdict(observation);row['disconnect_decision']=decision
        quiet=0. if guard_state.quiet_since is None else state.time-guard_state.quiet_since
        if decision['allow_disconnect']:ready=True;break
    if ready:step(.01,0.,0.)
    doc=checkpoint.pack(model,state,reference,commands,tolerance=tolerance)
    return dict(ready_to_disconnect=ready,checkpoint=doc,trace=trace,max_sampled_energy_error=maximum,commands=commands,policy=asdict(controller.Policy()),mesh_stiffness=mesh_stiffness,tolerance=tolerance,dt=dt,quiet_time=quiet,observation_errors=observation_errors,elapsed_s=time.perf_counter()-began,scope='Exact-state motor-current feedback with optional bounded noisy disconnect observations in the translating flux model; brake engaged before unloading. No noisy inner motor loop, sensor, firmware or hardware qualification; sampled dwell does not prove continuous threshold satisfaction.')
