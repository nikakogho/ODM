"""Preloaded full-weight powered retrieval in the translating flux model."""
from dataclasses import replace
import time
import numpy as np
from scripts import motor_hold_reference as fixture,flux_continuation_contract as checkpoint


def run(duration=.02,dt=.0001,tolerance=1e-8,progress=None):
    if any(type(x) not in (int,float) or not np.isfinite(x) or x<=0 for x in (duration,dt)) or duration>.5 or dt>.0002:raise ValueError('Bounded positive retrieval horizon and controller timestep')
    m,s,_,inputs=fixture.initial();m=replace(m,gear=replace(m.gear,mesh_stiffness=1e5));y=np.asarray(s.physical).copy();size=14+6*m.mechanical.cells;y[size+3]=inputs['required_output_torque_Nm']/m.gear.mesh_stiffness;s=replace(s,physical=tuple(y));energy=fixture.h.accounted(m,s);c=m.gear.circuit;n=m.gear.ratio;r0=fixture.h.drive.rigid.reel.geometry(m.mechanical,y[6])['radius'];support=-inputs['required_output_torque_Nm']/r0;commands=[];trace=[];started=time.perf_counter();maximum=0.
    while s.time<duration:
        if time.perf_counter()-started>600 or len(commands)>=5000:raise RuntimeError('Declared retrieval runtime/command budget')
        y=np.asarray(s.physical);geo=fixture.h.drive.rigid.reel.geometry(m.mechanical,y[6]);r=geo['radius'];z=min(1.,s.time/.1);ref=-.1*(3*z*z-2*z**3);accel=-.1*(6*z-6*z*z)/.1 if z<1 else 0.;effective=m.mechanical.dry_mass+m.mechanical.material.density*m.mechanical.total_length+geo['effective_mass']+(m.gear.output_inertia+n*n*c.inertia)/r**2
        target=r*(-support+effective*(accel+20*(ref-y[7])))/(n*c.kt)
        damping=max(0.,2*.8*np.sqrt(c.inertia*m.gear.mesh_stiffness/n**2)-c.viscous-m.gear.mesh_damping/n**2)
        target-=damping*(y[size+1]-n*y[size+2])/c.kt;target=float(np.clip(target,-120.,120.));voltage=(c.motor_resistance+c.esc_resistance)*target+c.kt*y[size+1]+.1*(target-y[size]);duty=float(np.clip(voltage/y[size+4],-1.,1.));command=dict(time=s.time,duty=duty,clutch_capacity=1000.,brake_capacity=0.,connected=True,isolated=False,dump=False);commands.append(command);settings={k:v for k,v in command.items() if k!='time'}
        s,_=checkpoint.hybrid.advance(m,s,min(dt,duration-s.time),tolerance=tolerance,**settings);y=np.asarray(s.physical);error=fixture.h.accounted(m,s)-energy;maximum=max(maximum,abs(error));row=dict(time=s.time,body_height=float(y[1]),body_vertical_speed=float(y[4]),paid_length=float(y[6]),payout_speed=float(y[7]),reference_speed=ref,current=float(y[size]),motor_speed=float(y[size+1]),bus=float(y[size+4]),battery_current=float((y[size+5]-y[size+4])/c.battery_resistance),target_current=target,duty=duty,energy_error=float(error),modes=s.modes);trace.append(row)
        if progress is not None:progress(row)
    return dict(checkpoint=checkpoint.pack(m,s,energy,commands,tolerance=tolerance),trace=trace,commands=commands,max_energy_error=maximum,duration=duration,dt=dt,tolerance=tolerance,elapsed_s=time.perf_counter()-started,scope='Preloaded translating 160 kg reference, exact-state feedback, provisional 120 A command clamp and ideal-lock clutch. No hardware current rating, start-from-brake, stopping sequence, rotating harness or empirical validation.')
