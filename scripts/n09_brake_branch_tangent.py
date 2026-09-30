"""Opt-in correction of the held-brake Newton matrix at guide contact loss."""
import numpy as np
from scripts import n09_brake_only_tangent as base,n09_rolling_tangent as old,n09_branch_guide_tangent as branch


class Prepared(base.Prepared):
    def evaluate(self,m,env,state,fixed,dump_active,before_contact=None):
        J=super().evaluate(m,env,state,fixed,dump_active,before_contact)
        fake=base.surrogate(state,self.gear_angle)
        if before_contact is not None:before_contact()
        oldK,oldC=old.evaluate(m,env,fake,fixed)
        if before_contact is not None:before_contact()
        newK,newC=branch.evaluate(m,env,fake,fixed)
        ix=np.ix_(self.active,self.active);n=len(self.active)
        J[n:2*n,:n]+=self.inverse@(newK-oldK)[ix];J[n:2*n,n:2*n]+=self.inverse@(newC-oldC)[ix]
        return J
