"""Read-only actual rotating drivetrain adapter for the existing unload law.

Only a control observation is reduced; the physical plant is never replaced.
The controller is intended for an already brake-locked output. It cannot
authorize brake release, electrical isolation, or clutch disconnection.
"""
import numpy as np
from scripts import unload_controller_reference as reference


def observation(model,state):
    y=np.asarray(state,dtype=float)
    if y.shape!=(model.size,) or not np.all(np.isfinite(y)):
        raise ValueError('Complete finite appended-person state')
    n=24+6*model.drive.mechanical.cells
    delta=y[7]/model.drive.gear.ratio-y[8]
    return np.array([y[n],y[16],y[17],delta,y[n+1],y[n+2]])


def command(model,state,*,initial_delta,initial_current,elapsed,policy=reference.Policy()):
    values=observation(model,state)
    return reference.controls(model.drive.gear,initial_delta,initial_current,elapsed,values,policy)
