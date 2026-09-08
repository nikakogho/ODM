"""Passive fixed-world receiver and lower-body pad boundary ports.

These are explicit constitutive boundaries, not capture or active balancing.
Normals point into free space; pad damping acts only during compression.
"""
from dataclasses import dataclass
import numpy as np
from .stage12a2_energy_ports import finite,EnergyError
from . import stage08a_multibody_3d as body


def vector(value,name):
    if len(value)!=3: raise EnergyError(name+' requires three components')
    for x in value: finite(x,name)


@dataclass(frozen=True)
class ReceiverSpring:
    target: tuple
    stiffness: float
    damping: float
    capacity: float
    def __post_init__(self):
        vector(self.target,'receiver target')
        finite(self.stiffness,'receiver stiffness',positive=True)
        finite(self.damping,'receiver damping',nonnegative=True)
        finite(self.capacity,'receiver capacity',positive=True)


@dataclass(frozen=True)
class Pad:
    local_point: tuple
    normal: tuple
    plane_offset: float
    stiffness: float
    closing_damping: float  # N s / m^2, multiplied by penetration.
    capacity: float
    def __post_init__(self):
        vector(self.local_point,'pad mount'); vector(self.normal,'pad normal')
        if abs(np.linalg.norm(self.normal)-1)>1e-12: raise EnergyError('pad normal must be unit')
        finite(self.plane_offset,'plane offset')
        finite(self.stiffness,'pad stiffness',positive=True)
        finite(self.closing_damping,'pad closing damping',nonnegative=True)
        finite(self.capacity,'pad capacity',positive=True)


def receiver_port(model,position,velocity):
    p=np.asarray(position,dtype=float); v=np.asarray(velocity,dtype=float)
    if p.shape!=(3,) or v.shape!=(3,) or not np.all(np.isfinite(np.r_[p,v])): raise EnergyError('invalid receiver state')
    displacement=p-model.target; force=-model.stiffness*displacement-model.damping*v
    if np.linalg.norm(force)>model.capacity: raise EnergyError('receiver constitutive capacity exceeded')
    return {'force':force,'energy':float(.5*model.stiffness*(displacement@displacement)),
            'potential_rate':float(model.stiffness*(displacement@v)),'heat_power':float(model.damping*(v@v))}


def pad_port(model,lower):
    arm=np.array(body.rotate(lower.quaternion,model.local_point)); point=np.array(lower.position)+arm
    velocity=np.array(lower.velocity)+np.cross(lower.omega,arm); normal=np.array(model.normal)
    penetration=max(0.,float(model.plane_offset-normal@point)); rate=float(-normal@velocity)
    closing=max(0.,rate); load=model.stiffness*penetration+model.closing_damping*penetration*closing
    if load>model.capacity: raise EnergyError('pad constitutive capacity exceeded')
    force=load*normal
    return {'force':force,'torque':np.cross(arm,force),'point':point,'penetration':penetration,'normal_load':load,
            'energy':.5*model.stiffness*penetration**2,'potential_rate':model.stiffness*penetration*rate,
            'heat_power':model.closing_damping*penetration*closing**2}


def evaluate(material,lower,receiver=None,pads=()):
    result={'endpoint_force':np.zeros(3),'lower_force':np.zeros(3),'lower_torque':np.zeros(3),
            'energy':0.,'potential_rate':0.,'heat_power':0.,'receiver':None,'pads':[]}
    if receiver is not None:
        row=receiver_port(receiver,material.q[6:9],material.v[6:9]); result['receiver']=row
        result['endpoint_force']=row['force']
        for key in ('energy','potential_rate','heat_power'): result[key]+=row[key]
    for pad in pads:
        row=pad_port(pad,lower); result['pads'].append(row)
        result['lower_force']+=row['force']; result['lower_torque']+=row['torque']
        for key in ('energy','potential_rate','heat_power'): result[key]+=row[key]
    return result
