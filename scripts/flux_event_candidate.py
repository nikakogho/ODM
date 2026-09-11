"""Implicit smooth intervals with a bounded existing explicit event bridge."""
import time
import math
import numpy as np
from scripts import flux_interval_candidate as implicit


def advance(model,state,duration,*,event_tolerance=1e-12,**settings):
    if type(duration) not in (int,float) or not math.isfinite(duration) or duration<=0:raise ValueError('Positive finite hybrid duration')
    implicit.h.validate(model,state)
    if type(event_tolerance) not in (int,float) or not 0<event_tolerance<=1e-9:raise ValueError('Bounded event localization tolerance')
    end=state.time+duration;before=implicit.h.accounted(model,state);started=time.perf_counter();bridges=[]
    for _ in range(16):
        remaining=end-state.time
        if remaining<=0:return state,dict(energy_error=implicit.h.accounted(model,state)-before,bridges=bridges)
        try:
            result,report=implicit.advance(model,state,remaining,**settings)
            return result,dict(energy_error=implicit.h.accounted(model,result)-before,bridges=bridges)
        except implicit.h.drive.Transition:
            lo=0.;hi=remaining;good=state
            for _ in range(80):
                if time.perf_counter()-started>120:raise RuntimeError('Hybrid interval budget')
                if hi-lo<=event_tolerance:break
                mid=(lo+hi)/2
                try:trial,_=implicit.advance(model,state,mid,**settings);lo=mid;good=trial
                except implicit.h.drive.Transition:hi=mid
            # Restart slightly before the bracket: rounding a saved gradient
            # right on the capacity boundary can change its static certificate.
            wave=np.sqrt(model.mechanical.material.ea/model.mechanical.material.density);c=model.gear.circuit;frequency=np.sqrt(model.gear.mesh_stiffness*(1/(model.gear.ratio**2*c.inertia)+1/model.gear.output_inertia))
            limit=float(min(1e-5,.01*good.physical[6]/model.mechanical.cells/(wave+abs(good.physical[7])),c.inductance/(c.motor_resistance+c.esc_resistance+c.snubber_resistance)/10,.05/frequency,implicit.h.drive.rigid.environment_step_limit(model)))
            if 16*event_tolerance>limit/4:raise ValueError('Event tolerance must resolve explicit bridge timescale')
            rollback=min(lo,max(16*event_tolerance,min(remaining*1e-4,limit/4)));bridge_start=lo-rollback
            good=state if bridge_start==0 else implicit.advance(model,state,bridge_start,**settings)[0]
            bridge=min(end-good.time,hi-bridge_start+8*event_tolerance)
            commands={k:v for k,v in settings.items() if k in ('duty','connected','isolated','dump')};capacity=settings.get('brake_capacity',150.);caps=(settings.get('clutch_capacity',0.),capacity);old_modes=good.modes or implicit.h.drive.evaluate(model,good.physical,caps=caps,**commands)[1]['modes']
            try:next_state=implicit.h.step(model,good,bridge,caps=caps,event_tolerance=event_tolerance/4,**commands)
            except ValueError as error:
                required=implicit.h.drive.evaluate(model,good.physical,caps=caps,selected=old_modes,event_probe=True,**commands)[1]['port_forces']
                raise ValueError(f'Bridge rejected: start={good.time}, dt={bridge}, modes={good.modes}, u={good.physical[7]}, static reaction={required}') from error
            if next_state.modes==old_modes:raise RuntimeError('Explicit event bridge did not resolve a mode change')
            bridges.append(dict(start=good.time,end=next_state.time,before=old_modes,after=next_state.modes));state=next_state
    raise RuntimeError('Hybrid interval event budget')
