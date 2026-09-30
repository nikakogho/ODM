"""Closed-inlet supported charging: exact stationary caliper subspace.

All four supply openings are identically zero, exhaust openings one, ambient
chambers at static spring/pad balance, and controls remain brake-applied.
Only tank/manifold, regulator, relief and walls evolve. No release, leak,
nonzero gravity, faulted caliper or moving housing is represented here.
"""
import numpy as np
from scripts import n10_caliper_bank as bank


class Closed:
    def __init__(self,p):
        self.p=p;self.initial=bank.initial(p,np.zeros(p.supply.count))
        self.indices=np.r_[np.arange(5),p.air_size-1,np.arange(p.valve_end,p.size)].astype(int)
        self.omitted=np.array([i for i in range(p.size) if i not in self.indices])
        self.controls=(bank.supply.gas.Control(),)*p.supply.count

    def expand(self,z):
        z=np.asarray(z,dtype=float)
        if z.shape!=self.indices.shape or not np.all(np.isfinite(z)):raise ValueError('Exact closed-inlet coordinates required')
        y=self.initial.copy();y[self.indices]=z;return y

    def compress(self,y):
        y=np.asarray(y,dtype=float)
        if y.shape!=(self.p.size,) or not np.array_equal(y[self.omitted],self.initial[self.omitted]):raise ValueError('Only the stationary closed caliper subspace is allowed')
        return y[self.indices]

    def evaluate(self,z,controls,bus,gravity,regulator_fault):
        if tuple(controls)!=self.controls or np.shape(gravity)!=(self.p.supply.count,) or np.any(np.asarray(gravity)!=0):raise ValueError('Closed healthy calipers and zero axial gravity required')
        y=self.expand(z);rates,meta=bank.evaluate(self.p,y,controls,bus,gravity,regulator_fault)
        # The independent algebra gives zero. Fail on a material residual;
        # retain the floating-point residual as diagnostic, not hidden work.
        residual=float(max(abs(rates[self.omitted])))
        if residual>1e-8:raise ValueError('Claimed stationary caliper subspace is not invariant')
        meta['stationary_caliper_roundoff_max']=residual
        return rates[self.indices],meta
