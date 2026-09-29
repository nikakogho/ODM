"""Editable discrete bending energy with complete payout-coordinate reaction.

U = sum EI/H_i (1 - tangent_i dot tangent_(i+1)), H_i = (h_i+h_(i+1))/2.
Small-turn continuum limit: one-half integral EI*kappa^2 ds. End tangents are
not clamped. This is a candidate law, not measured rope bending behavior.
"""
from dataclasses import dataclass
import numpy as np
from experiments import variational_winding as w


@dataclass(frozen=True)
class Parameters:
    rigidity: float = 0.

    def __post_init__(self):
        if type(self.rigidity) not in (int,float) or not np.isfinite(self.rigidity) or self.rigidity<0:raise ValueError('Finite nonnegative bending rigidity (N m^2)')


def evaluate(m,q,p):
    q=np.asarray(q);w.validate(m,q);force=np.zeros(m.size)
    if p.rigidity==0:return force,0.
    points,maps=w.kinematics(m,q)[3:];edges=np.diff(points,axis=0);lengths=np.linalg.norm(edges,axis=1)
    if np.min(lengths)<1e-10:raise ValueError('Unresolved bending segment length')
    tangents=edges/lengths[:,None];nodal=np.zeros_like(points);energy=0.
    for i in range(m.cells-1):
        h,hp,_=w.reference_element(m,q[6],i);hn,hpn,_=w.reference_element(m,q[6],i+1)
        dual=(h+hn)/2;dual_prime=(hp+hpn)/2;scale=p.rigidity/dual
        a=tangents[i];b=tangents[i+1];dot=float(a@b)
        # Antiparallel elements have an ambiguous hairpin curvature axis.
        if dot<-.9999:raise ValueError('Unresolved hairpin requires spatial refinement/contact')
        da=-scale*(b-dot*a)/lengths[i];db=-scale*(a-dot*b)/lengths[i+1]
        value=scale*(1-dot);nodal[i]+=da;nodal[i+1]+=-da+db;nodal[i+2]-=db;energy+=value
        force[6]+=value*dual_prime/dual
    for mapping,load in zip(maps,nodal):force+=mapping.T@load
    # Reference integration length changes with payout: omitting this term
    # creates or destroys bending energy even with all spatial points fixed.
    return force,float(energy)
