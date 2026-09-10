"""Bounded step doubling with immutable states and explicit rejection statistics."""
from dataclasses import dataclass,replace
import numpy as np


@dataclass(frozen=True)
class Tolerances:
    absolute: float = 1e-8
    relative: float = 1e-8
    minimum_step: float = 1e-14
    maximum_depth: int = 32
    maximum_calls: int = 512

    def __post_init__(self):
        for x in (self.absolute,self.relative,self.minimum_step):
            if type(x) not in (int,float) or not np.isfinite(x) or x<=0:raise ValueError('Positive finite adaptive tolerance')
        for x in (self.maximum_depth,self.maximum_calls):
            if type(x) is not int or x<1:raise ValueError('Positive integer adaptive budget')


def step(advance,state,dt,vector,*,topology=lambda state:None,tolerances=Tolerances()):
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite step')
    statistics=dict(calls=0,rejected=0,accepted=0,largest_accepted_error=0.,smallest_step=dt)
    def call(s,t):
        if statistics['calls']>=tolerances.maximum_calls:raise RuntimeError('Adaptive trial call budget exhausted')
        statistics['calls']+=1;return advance(s,t)
    def solve(s,t,depth,coarse=None):
        if depth>tolerances.maximum_depth:raise RuntimeError('Adaptive refinement domain exhausted')
        if coarse is None:coarse=call(s,t)
        mid=call(s,t/2);fine=call(mid,t/2)
        a=np.asarray(vector(coarse),dtype=float);b=np.asarray(vector(fine),dtype=float)
        if a.shape!=b.shape or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):raise ValueError('Finite matching error vectors required')
        scale=tolerances.absolute+tolerances.relative*np.maximum(abs(a),abs(b));error=float(np.max(abs(a-b)/scale))
        if topology(coarse)!=topology(fine):error=float('inf')
        if error<=1:
            statistics['accepted']+=1;statistics['largest_accepted_error']=max(statistics['largest_accepted_error'],error);statistics['smallest_step']=min(statistics['smallest_step'],t/2)
            return fine
        statistics['rejected']+=1
        # A caller may supply a tiny calendar-boundary remainder. It may pass
        # the same error test, but must not be refined below this floor.
        if t/2<tolerances.minimum_step:raise RuntimeError('Adaptive refinement domain exhausted')
        left=solve(s,t/2,depth+1,mid)
        return solve(left,t/2,depth+1)
    return solve(state,dt,0),statistics


def lifecycle_vector(state):
    s=state.hybrid.drive
    return (*s.q,*s.v,*s.circuit,s.clutch_heat,s.brake_heat,s.environment_heat,state.hybrid.projection_work,state.fracture_heat)


def lifecycle_topology(state):return state.crossed,state.failed,state.anchor is not None,state.hybrid.modes


def lifecycle_step(advance,state,dt,*,tolerances=Tolerances()):
    if state.hybrid.drive.time+dt==state.hybrid.drive.time:raise ValueError('Timestep cannot advance the clock')
    end,statistics=step(advance,state,dt,lifecycle_vector,topology=lifecycle_topology,tolerances=tolerances)
    target=state.hybrid.drive.time+dt;correction=target-end.hybrid.drive.time
    if abs(correction)>1e-12*max(1.,abs(target)):raise RuntimeError('Substep clock error exceeds roundoff bound')
    # Repeated floating additions must not alter the digital sampling clock.
    # No physical state or ledger is adjusted here.
    end=replace(end,hybrid=replace(end.hybrid,drive=replace(end.hybrid.drive,time=target)))
    statistics['clock_correction']=correction
    return end,statistics
