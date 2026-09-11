"""Simulation-only motor-to-brake transfer; exact-state policy, not hardware control."""
from dataclasses import replace
import numpy as np
from scripts import motor_hold_reference as fixture,flux_continuation_contract as checkpoint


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
