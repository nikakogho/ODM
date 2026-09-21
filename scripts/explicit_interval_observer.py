"""Observe a single event-free solver interval without changing its equations.

Dense observations carry the solver's raw passive ledgers, not independently
reintegrated heat. Use them for kinematics/forces only; use the continuation
endpoint for corrected heat and energy. Not a restart representation.
"""
from dataclasses import asdict
from types import SimpleNamespace
import numpy as np
from scripts import person_event_continuation as motion,phase_transition_interval as phase
from scripts.compiled_interval_backend import injected


def observer(model,state):
    motion.validate_state(state)
    if state.modes is None or state.events:raise ValueError('Known modes and empty event history required')
    mechanical=model.base.drive.mechanical
    if mechanical.fixed_hook is not None:raise ValueError('Free receiver endpoint required')
    y=np.array(state.physical);lock=phase.static.Sticking(mechanical.carrier,y[:9],y[9:18],clutch=state.modes[0]==0,brake=state.modes[1]==0) if 0 in state.modes else None
    ids=np.arange(9) if lock is None else lock.active;n=len(ids)
    origin=np.r_[y[:9][ids],y[9:18][ids],y[18:],0.]
    captured=[]
    def solve(*args,**kwargs):
        result=phase.solve_ivp(*args,**kwargs);captured.append(result);return result
    interval=injected(phase.advance,solve_ivp=solve)
    advance=injected(motion.advance,interval=SimpleNamespace(**{**vars(phase),'advance':interval}))
    def trace():
        if len(captured)!=1 or any(len(events) for events in (captured[0].t_events or [])):
            raise ValueError('Exactly one event-free fixed-mode interval required')
        result=captured[0]
        def physical(t):
            if not np.isfinite(t) or t<result.t[0] or t>result.t[-1]:raise ValueError('Dense query outside actual interval')
            z=origin+result.sol(t)
            q=z[:n] if lock is None else lock.expand(z[:n])
            v=z[n:2*n] if lock is None else lock.mapping(z[:n])@z[n:2*n]
            return np.r_[q,v,z[2*n:-1]]
        return result.t.copy(),physical
    return advance,trace
