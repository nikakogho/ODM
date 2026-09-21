"""Explicit four-corner candidate retaining total vertical strap stiffness.

Fresh initially aligned supported scenarios only; not a moving-state remap.
Massless strap connectors remain an assumption, not a manufactured harness.
"""
from dataclasses import replace
import numpy as np


def candidate(model):
    base=model.base
    if len(base.straps)!=2 or base.routed_straps or base.contacts or base.joint_cones:raise ValueError('Two straight straps required')
    a,b=base.straps
    if a.segment!=0 or b.segment!=0 or (a.rest,a.stiffness,a.damping)!=(b.rest,b.stiffness,b.damping):raise ValueError('Matched root straps required')
    if a.chassis_point!=(.12,0.,.05) or b.chassis_point!=(-.12,0.,-.05) or a.body_point!=(.12,.1,.05) or b.body_point!=(-.12,.1,-.05):raise ValueError('Declared diagonal baseline geometry required')
    straps=tuple(replace(a,chassis_point=(x,0.,z),body_point=(x,.1,z),stiffness=a.stiffness/2,damping=a.damping/2) for x in (-.12,.12) for z in (-.05,.05))
    return replace(model,base=replace(base,straps=straps))


def vertical_rotation_stiffness(model):
    """Vertical extension contribution to roll/pitch tangent, not full stiffness."""
    value=np.zeros((2,2))
    for s in model.base.straps:
        x,_,z=s.chassis_point;v=np.array([-z,x]);value+=s.stiffness*np.outer(v,v)
    return value
