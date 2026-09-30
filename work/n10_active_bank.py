"""Exact repeated active calipers with stationary, applied inactive calipers.

The full bank law is still evaluated. This is only for identical commands,
zero housing-axis gravity, healthy inactive valves and their initial state.
No averaging, contact deletion, altered flow or ledger reset is permitted.
"""
import numpy as np
from scripts import n10_caliper_bank as bank


class Active:
    def __init__(self,p):
        self.p=p;self.initial=bank.initial(p,np.zeros(p.supply.count));first=p.active_calipers[0]
        self.indices=np.r_[np.arange(5),np.arange(5+8*first,13+8*first),p.air_size-1,
            np.arange(p.air_size+3*first,p.air_size+3*first+3),np.arange(p.valve_end,p.size)].astype(int)
        self.controls=tuple(bank.supply.gas.Control(release=i in p.active_calipers) for i in range(p.supply.count))

    def expand(self,z,rate=False):
        z=np.asarray(z,dtype=float)
        if z.shape!=self.indices.shape or not np.all(np.isfinite(z)):raise ValueError('Finite exact active-subspace coordinates required')
        y=np.zeros_like(self.initial) if rate else self.initial.copy();y[self.indices]=z
        p=self.p;first=p.active_calipers[0]
        for i in p.active_calipers[1:]:
            y[5+8*i:13+8*i]=y[5+8*first:13+8*first]
            y[p.air_size+3*i:p.air_size+3*i+3]=y[p.air_size+3*first:p.air_size+3*first+3]
        return y

    def compress(self,y):
        y=np.asarray(y,dtype=float)
        if y.shape!=(self.p.size,) or not np.all(np.isfinite(y)):raise ValueError('Full finite bank state required')
        z=y[self.indices]
        if not np.array_equal(y,self.expand(z)):raise ValueError('Changed inactive or asymmetric active state is outside this exact subspace')
        return z

    def evaluate(self,z,controls,bus,gravity,regulator_fault='healthy'):
        if tuple(controls)!=self.controls or np.shape(gravity)!=(self.p.supply.count,) or np.any(np.asarray(gravity)!=0):raise ValueError('Declared release commands and zero gravity required')
        rate,meta=bank.evaluate(self.p,self.expand(z),controls,bus,gravity,regulator_fault)
        reduced=rate[self.indices];residual=float(max(abs(rate-self.expand(reduced,rate=True))))
        if residual>1e-8:raise ValueError('Active subspace is not invariant')
        meta['subspace_roundoff_max']=residual
        return reduced,meta
