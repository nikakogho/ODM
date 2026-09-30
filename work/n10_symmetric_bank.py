"""Exact repeated-caliper coordinates, only for identical supported inputs.

No new force/flow law. Every evaluation reconstructs the existing full bank;
asymmetry is rejected, never averaged. Export ledgers remain per physical
caliper when expanded, so accounting still counts four real units.
"""
import numpy as np
from scripts import n10_caliper_bank as bank


def indices(p):
    return np.r_[np.arange(13),p.air_size-1,np.arange(p.air_size,p.air_size+3),np.arange(p.valve_end,p.size)].astype(int)


def expand(p,reduced):
    keep=indices(p);z=np.asarray(reduced,dtype=float)
    if z.shape!=(len(keep),) or not np.all(np.isfinite(z)):raise ValueError('Exact finite symmetric coordinate layout required')
    full=np.empty(p.size);full[keep]=z
    for i in range(1,p.supply.count):
        full[5+8*i:13+8*i]=full[5:13];full[p.air_size+3*i:p.air_size+3*i+3]=full[p.air_size:p.air_size+3]
    return full


def compress(p,full):
    y=np.asarray(full,dtype=float)
    if y.shape!=(p.size,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite full bank required')
    z=y[indices(p)]
    if not np.array_equal(expand(p,z),y):raise ValueError('Asymmetric bank cannot use exact repeated-caliper reduction')
    return z


def evaluate(p,z,controls,bus,gravity,regulator_fault='healthy',relief_fault='healthy'):
    if len(controls)!=p.supply.count or any(c!=controls[0] for c in controls) or np.shape(gravity)!=(p.supply.count,) or not np.all(np.asarray(gravity)==gravity[0]):raise ValueError('Identical supported commands/gravity required')
    rates,meta=bank.evaluate(p,expand(p,z),controls,bus,gravity,regulator_fault,relief_fault)
    return compress(p,rates),meta
