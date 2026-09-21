"""Low-frequency series-compliance controller design for a vertical receiver.

Only controller coefficients use this reduction. The plant retains the free
terminal mass, full spatial cable, rotating carrier, straps and person.
"""
from dataclasses import replace
import numpy as np
from scripts import compliant_receiver_person as receiver,person_tracking_policy as person
from scripts import cached_person_command as cached


def build(model,state,required_output_torque,**kwargs):
    if not isinstance(model,receiver.Model):raise ValueError('Explicit finite-receiver model')
    y=np.asarray(state,dtype=float);receiver.receiver(model,y)
    if np.any(y[21:24]) or np.max(abs(np.array(model.anchor)[[0,2]]-y[18:21][[0,2]]))>1e-12 or model.anchor[1]<=y[19]:
        raise ValueError('Initially stationary, vertically preloaded receiver for this design')
    # Reuse the existing centered cable+strap coefficient design. This local
    # reference exists solely to obtain its gains/parameters; no physical state
    # is advanced or constrained by it, and the returned model stays free.
    reference=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,fixed_hook=tuple(map(float,y[18:21])))))
    policy=person.build(reference,y[:-1],required_output_torque,**kwargs)
    k=policy.parameters.stiffness;c=policy.parameters.damping;kr=model.stiffness[1];cr=model.damping[1]
    effective=1/(1/k+1/kr);damping=effective**2*(c/k**2+cr/kr**2)
    parameters=replace(policy.parameters,stiffness=float(effective),damping=float(damping))
    return replace(policy,parameters=parameters,gain=tuple(map(float,person.drive_control.tracking.gain(parameters))))


def command(policy,model,time,state):
    y=np.asarray(state,dtype=float);receiver.receiver(model,y)
    return cached.command(policy,model.base,time,y[:-1])
