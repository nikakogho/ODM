"""Adaptive high-order reference for the closed sliding-traction model.

This solver is stateless across explicit command intervals. It is not the
supported runtime and has no static/kinetic event switching. Its tolerances
must be validated against refinement and the guarded fixed-RK4 reference.
"""
from dataclasses import dataclass
import time
import numpy as np
from scipy.integrate import solve_ivp
from . import r13_sliding_traction as sliding
from .stage12a2_energy_ports import finite, EnergyError


@dataclass(frozen=True)
class Settings:
    rtol: float = 1e-9
    atol: float = 1e-12
    max_step: float = .0005
    def __post_init__(self):
        for name in ('rtol','atol','max_step'): finite(getattr(self,name),name,positive=True)
        if self.rtol<1e-12 or self.rtol>1e-4: raise EnergyError('reference relative tolerance outside supported input range')


def advance(model,state,duration,traction=sliding.Traction(),force=None,settings=Settings(),save_trace=False):
    finite(duration,'reference interval',positive=True); sliding.chain.validate(model,state.mechanical)
    initial=sliding.evaluate(model,state,traction,force); s=state.mechanical; size=len(s.q)
    y=np.array((*s.q,*s.v,s.work,s.constraint_work,state.friction_heat)); start=time.perf_counter()
    def unpack(z,t):
        mechanical=sliding.chain.State(tuple(map(float,z[:size])),tuple(map(float,z[size:2*size])),float(t),float(z[-3]),float(z[-2]))
        return sliding.State(mechanical,float(z[-1]))
    def rhs(t,z):
        current=unpack(z,t); row=sliding.evaluate(model,current,traction,force)
        return np.concatenate((current.mechanical.v,row['acceleration'],(row['power'],row['constraint_power'],row['friction_power_loss'])))
    end=s.time+duration
    if not end>s.time: raise EnergyError('reference interval below clock resolution')
    result=solve_ivp(rhs,(s.time,end),y,method='DOP853',rtol=settings.rtol,atol=settings.atol,max_step=settings.max_step)
    if not result.success or result.t[-1]!=end: raise EnergyError(f'adaptive reference did not complete: {result.message}')
    final=unpack(result.y[:,-1],end); row=sliding.evaluate(model,final,traction,force)
    balance=row['energy']+final.friction_heat-final.mechanical.work-final.mechanical.constraint_work
    initial_balance=initial['energy']+state.friction_heat-s.work-s.constraint_work
    report={'method':'DOP853','rtol':settings.rtol,'atol':settings.atol,'max_step':settings.max_step,
                  'evaluations':result.nfev,'accepted_steps':len(result.t)-1,'elapsed_s':time.perf_counter()-start,
                  'energy_error':balance-initial_balance,'constraint_gap':row['constraint_gap'],
                  'constraint_speed':row['constraint_speed'],'minimum_final_normal':row['minimum_normal_per_length']}
    if save_trace:
        report['trace']=[{'time':float(t),'q':result.y[:size,k].tolist(),'v':result.y[size:2*size,k].tolist(),
                          'friction_heat':float(result.y[-1,k])} for k,t in enumerate(result.t)]
    return final,report
