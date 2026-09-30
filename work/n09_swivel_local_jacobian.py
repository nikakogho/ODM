"""Incident-guide-element force probes for the existing yaw Newton matrix.

Only cable-node columns use locality. Global geometry/guide/yaw columns still
use the full force port. Existing variable-metric terms and physical RHS stay.
"""
from contextlib import contextmanager
import numpy as np
from scripts import n09_rolling_guide_kernel as port
from scripts.variational_dissipation import quadrature_rule
from work import n09_swivel_held_jacobian as original,n09_swivel_local_contact as contact


class Prepared(original.Prepared):
    def __init__(self,*args):
        super().__init__(*args);self.base_q=None;self.base_v=None;self.base_force=None
        self.guide=port.parameters(self.env.guide);self.nodes,self.weights=quadrature_rule(self.env.order)

    def force(self,q,v,current):
        if self.base_q is None:return super().force(q,v,current)
        changed=np.flatnonzero((q!=self.base_q)|(v!=self.base_v))
        if len(changed)!=1 or not 7<=changed[0]<7+3*self.mm.cells:return super().force(q,v,current)
        index=int(changed[0]);cell=(index-7)//3;first=cell;last=min(self.mm.cells,cell+2)
        # Non-guide terms retain exactly the original whole-force finite probe.
        f=original.conservative(self.params,q)+self.env.base(q,v)[0]
        g=self.m.electrical.gear;c=g.circuit;mesh=g.mesh_stiffness*(q[-2]/g.ratio-q[-1])+g.mesh_damping*(v[-2]/g.ratio-v[-1])
        f[-2]+=c.kt*current-mesh/g.ratio-c.viscous*v[-2];f[-1]+=mesh-g.output_viscous*v[-1]
        full=self.base_force+contact.force(self.params,q,v,self.guide,self.nodes,self.weights,first,last)-contact.force(self.params,self.base_q,self.base_v,self.guide,self.nodes,self.weights,first,last)
        self.force_evaluations+=1
        return (f+full)[self.active]

    def evaluate(self,state,dump_active,before_force=None):
        self.base_q=np.array(state.q);self.base_v=np.array(state.v)
        self.base_force=port.evaluate(self.mm,self.base_q,self.base_v,self.env.guide,self.env.order)[0]
        try:return super().evaluate(state,dump_active,before_force)
        finally:self.base_q=self.base_v=self.base_force=None


@contextmanager
def installed():
    old=original.Prepared
    original.Prepared=Prepared
    try:yield
    finally:original.Prepared=old
