"""Conservative finite-thickness contact port for the variational coordinates.

No contact damping/friction here: the inherited physical material-velocity
quadrature is not yet joined. Closest-feature and local-exclusion limits remain
explicit. This does not guarantee nonpenetration or knot/jam resolution.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_winding as w
from work import r11_self_contact as contact


@dataclass(frozen=True)
class Parameters:
    enabled: bool = False
    stiffness: float = 100000.
    order: int = 8

    def __post_init__(self):
        if type(self.enabled) is not bool:raise ValueError('Explicit contact enable flag')
        contact.Model(stiffness=self.stiffness,order=self.order,damping=0.)


def evaluate(m,q,p,compiled=True):
    force=np.zeros(m.size)
    if not p.enabled:return force,0.,0
    if len(m.mesh_offsets):raise ValueError('Nonuniform self-contact reference measures/exclusions are not integrated yet')
    q=np.asarray(q);w.validate(m,q);points,maps=w.kinematics(m,q)[3:];h=q[6]/m.cells
    row=contact.cable(contact.Model(diameter=m.diameter,stiffness=p.stiffness,damping=0.,order=p.order),points,np.zeros_like(points),float(h),compiled=compiled)
    if row['pairs'] and h<=2*m.diameter:raise ValueError('Active contact outside fixed local-exclusion topology')
    for mapping,load in zip(maps,row['force']):force+=mapping.T@load
    # Here qdot is mesh velocity, not the old material-velocity state. The
    # conservative chain rule therefore maps nodal forces directly and adds
    # the explicit reference-measure derivative, without a second transport map.
    force[6]-=row['energy']/q[6]
    return force,row['energy'],row['pairs']
