"""Stateless, bounded explicit subcycling for nonlinear spatial cable intervals.

No physical domain error is retried or suppressed. Commands/cut speeds must
be constant within an interval; callers split at every known command event.
"""
from dataclasses import replace
import math
from . import r10_planar_cable as cable
from .stage12a2_energy_ports import finite, EnergyError


def limit(model,state,wa=0.,wb=0.,end_forces=None):
    if end_forces is None: end_forces=((0.,)*model.dimension,)*2
    row=cable.evaluate(model,state,wa,wb,end_forces)
    h=(state.b-state.a)/model.cells
    speed=math.sqrt(model.ea*(1+2*model.hardening*row['maximum_strain'])/model.rho)
    limits=[.1*h/speed,.1*math.sqrt(model.rho/model.contact_stiffness),row['extra_dt_limit']*.8]
    if model.viscosity: limits.append(.025*model.rho*h*h/model.viscosity)
    if model.contact_damping: limits.append(.1*model.rho/model.contact_damping)
    if max(abs(wa),abs(wb)): limits.append(.1*h/max(abs(wa),abs(wb)))
    return min(limits)


def advance(model,state,dt,*,wa=0.,wb=0.,end_forces=None,max_step=math.inf,max_substeps=100000):
    finite(dt,'interval',positive=True)
    if not max_step>0 or math.isnan(max_step): raise EnergyError('invalid maximum substep')
    if type(max_substeps) is not int or max_substeps<1: raise EnergyError('invalid substep budget')
    if end_forces is None: end_forces=((0.,)*model.dimension,)*2
    target=state.time+dt
    if target<=state.time: raise EnergyError('interval below clock precision')
    current=state; count=0; smallest=math.inf; largest=0.
    while current.time<target:
        if count>=max_substeps: raise EnergyError('substep budget exhausted; no interval accepted')
        h=min(target-current.time,max_step,limit(model,current,wa,wb,end_forces))
        if current.time+h<=current.time: raise EnergyError('substep below clock precision')
        current=cable.step(model,current,h,wa=wa,wb=wb,end_forces=end_forces)
        count+=1; smallest=min(smallest,h); largest=max(largest,h)
    return current,{'substeps':count,'minimum_dt':smallest,'maximum_dt':largest}
