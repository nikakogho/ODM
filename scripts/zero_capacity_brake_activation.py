"""Arm a rising brake from a genuinely free, moving zero-capacity boundary.

No impulse or elapsed interval is inserted. Exact-rest activation requires a
separate complementarity initialization and is explicitly unsupported here.
"""
from dataclasses import replace
import numpy as np
from scripts import person_event_continuation as hybrid


def activate(model,state,*,mechanical,base,duty,clutch_Nm):
    hybrid.validate_state(state)
    if state.modes!=(0,2):raise ValueError('Locked clutch and explicitly free brake required')
    caps=(clutch_Nm,0.);n=36+6*mechanical.cells
    arguments=dict(mechanical=mechanical,base=base,friction_heat_indices=(n-2,n-1))
    before,row=hybrid.interval.phase.evaluate(model,state.physical,duty,caps,modes=state.modes,**arguments)
    slip=float(row['slip'][1])
    if not np.isfinite(slip) or abs(slip)<=1e-10:raise ValueError('Resolved nonzero brake slip required for this activation route')
    modes=(0,1 if slip>0 else -1)
    after,_=hybrid.interval.phase.evaluate(model,state.physical,duty,caps,modes=modes,**arguments)
    if not np.array_equal(before,after):raise ValueError('Zero-capacity arming must preserve the physical derivative')
    record=dict(time=state.time,kind='command',ports=(),before=state.modes,after=modes,projection_work=0.,capacities=caps)
    result=replace(state,modes=modes,events=(*state.events,record));hybrid.validate_state(result)
    return result
