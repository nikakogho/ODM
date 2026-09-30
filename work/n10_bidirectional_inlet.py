"""Alternative open bidirectional caliper supply passage, not a check valve.

Retains the existing finite nozzle/viscous restriction and valve fractions.
When chamber pressure exceeds manifold pressure, chamber upstream enthalpy
returns with the gas. This is an explicit different topology, not a repair of
historical one-way results or a sourced valve transient/flow qualification.
"""
import numpy as np


def evaluate(original,p,state,control,*,flow_fractions=None):
    if getattr(p,'bidirectional_supply',False):raise ValueError('Historical delta oracle requires the one-way base law')
    rates,meta=original(p,state,control,flow_fractions=flow_fractions)
    pr,tr,pc,tc=p_law(p,state)
    if pr>=pc:return rates,{**meta,'supply_topology':'bidirectional'}
    # Original evaluate already validates fractions, parameters and control.
    fraction=float(control.release and control.powered) if flow_fractions is None else flow_fractions[0]
    area=p.supply_area*(1. if control.supply_stuck_open else fraction)
    from scripts.n10_pneumatic import mass_flow
    supply=-mass_flow(p,pc,tc,pr,area)
    old=meta['supply_flow_kg_s'];delta=supply-old
    enthalpy=supply*p.cp*tc-old*p.cp*tr
    result=rates.copy();result[[0,1,2,3]]+=np.array([-delta,-enthalpy,delta,enthalpy])
    return result,{**meta,'supply_flow_kg_s':supply,'supply_topology':'bidirectional'}


def p_law(p,state):
    from scripts.n10_pneumatic import gas
    return gas(p,state)
