"""Passive load-dependent gearbox-loss screen for free-port force operators.

This is an assumed smooth friction law, not a manufacturer's efficiency map.
At substantial output speed, loss torque approaches fraction * |mesh torque|.
It adds no static holding ability and does not model temperature or wear.
"""
from dataclasses import dataclass
import numpy as np
from scripts import carrier_person_join as person,compliant_receiver_person as receiver


@dataclass(frozen=True)
class Parameters:
    fraction:float=.06
    speed_scale_rad_s:float=.01

    def __post_init__(self):
        if any(type(x) not in (int,float) or not np.isfinite(x) for x in (self.fraction,self.speed_scale_rad_s)) or not 0<=self.fraction<=.5 or self.speed_scale_rad_s<=0:
            raise ValueError('Finite loss fraction in [0,0.5] and positive smoothing speed')


def free_evaluator(base,parameters=Parameters()):
    if not callable(base) or not isinstance(parameters,Parameters):raise ValueError('Explicit free-port evaluator and loss parameters')
    def evaluate(model,state,duty=0.,caps=(0.,0.),**kwargs):
        if tuple(caps)!=(0.,0.):raise ValueError('Gear loss must enter before Coulomb selection; free ports only')
        if isinstance(model,person.Model):drive=model.drive
        elif isinstance(model,receiver.Model):drive=model.base.drive
        else:raise ValueError('Explicit supported person or finite-receiver layout')
        derivative,row=base(model,state,duty,caps,**kwargs);y=np.asarray(state,dtype=float)
        torque=-parameters.fraction*abs(row['mesh_torque'])*float(np.tanh(y[17]/parameters.speed_scale_rad_s))
        heat=-torque*y[17];force=np.zeros(9);force[8]=torque
        derivative=derivative.copy();matrix=person.current.cable.carrier.mass(drive.mechanical.carrier,y[:9])
        derivative[9:18]+=np.linalg.solve(matrix,force)
        heat_index=33+6*drive.mechanical.cells # existing output/gear loss heat, before clutch/brake
        derivative[heat_index]+=heat
        return derivative,dict(row,external_power=row['external_power']+torque*y[17],gear_load_loss_torque_Nm=torque,gear_load_loss_heat_rate_W=heat,
            scope='Additional assumed passive output-speed/load-dependent gearbox loss. Free-port operator only; must precede clutch/brake mode selection. No static friction, efficiency-map calibration, temperature or wear qualification.')
    return evaluate
