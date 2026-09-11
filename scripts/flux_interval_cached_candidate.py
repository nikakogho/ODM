"""Opt-in short-lived modified-Newton hint; unchanged physical equations."""
from dataclasses import dataclass,replace
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import flux_interval_candidate as reference
h=reference.h;quadrature=reference.quadrature


@dataclass(frozen=True)
class Cache:
    key:str
    created_at:float
    matrix:tuple


def advance(model,state,duration,*,duty=0.,clutch_capacity=0.,brake_capacity=150.,tolerance=1e-8,method='Radau',connected=True,isolated=False,dump=False,cache=None,maximum_cache_age=.005):
    h.validate(model,state)
    if any(type(v) not in (int,float) or not np.isfinite(v) for v in (duration,duty,clutch_capacity,brake_capacity,tolerance,maximum_cache_age)) or duration<=0 or not -1<=duty<=1 or min(clutch_capacity,brake_capacity)<0 or not 1e-12<=tolerance<=1e-3 or method not in ('Radau','BDF') or not 0<maximum_cache_age<=.01:raise ValueError('Explicit bounded interval and cache controls')
    switches=dict(connected=connected,isolated=isolated,dump=dump);caps=(clutch_capacity,brake_capacity);before=h.accounted(model,state);chosen=h.drive.evaluate(model,state.physical,duty,caps,**switches)[1]['modes']
    if state.modes is not None and chosen!=state.modes:state=replace(state,events=(*state.events,dict(time=state.time,kind='interval_reselection',before=state.modes,after=chosen)))
    state=h.project(model,replace(state,modes=chosen),tuple(i for i,value in enumerate(chosen) if value==0));initial=np.array(state.physical);n=model.mechanical.cells;size=14+6*n;fixed=(*((6,7) if chosen[1]==0 else ()),*((size+2,) if chosen[0]==0 else ()));active=np.array([i for i in range(size+6) if i not in fixed]);origin=initial[active];gi=int(np.where(active==14)[0][0]);began=time.perf_counter();phase='integration';counts=dict(integration=0,quadrature=0);key=repr((model,tuple(active),chosen,caps,connected,isolated,dump))
    if cache is not None:
        if not isinstance(cache,Cache) or cache.key!=key or type(cache.created_at) not in (int,float) or not np.isfinite(cache.created_at) or not 0<=cache.created_at<=state.time:raise ValueError('Compatible, nonfuture Jacobian hint')
        matrix=np.asarray(cache.matrix,dtype=float)
        if matrix.shape!=(len(active),len(active)) or not np.all(np.isfinite(matrix)):raise ValueError('Finite complete Jacobian hint')
    use_cache=cache is not None and state.time-cache.created_at<=maximum_cache_age
    def physical(increment):
        y=initial.copy();y[active]=origin+increment
        if chosen[0]==0:y[size+2]=y[7]/h.drive.rigid.reel.geometry(model.mechanical,y[6])['radius']
        return y
    def evaluate(t,increment,probe):
        counts[phase]+=1
        if counts[phase]>50000 or time.perf_counter()-began>90:raise RuntimeError('Cached interval budget')
        parts=(initial[14:14+3*n].reshape(n,3),increment[gi:gi+3*n].reshape(n,3))
        return h.drive.evaluate(model,physical(increment),duty,caps,selected=chosen,event_probe=probe,gradient_parts=parts,**switches)
    def rhs(t,increment):return evaluate(t,increment,True)[0][active]
    def jac(t,increment):
        matrix=np.zeros((len(active),len(active)))
        for j,index in enumerate(active):
            step=1e-6*max(1.,abs(initial[index]+increment[j]));delta=np.zeros_like(increment);delta[j]=step;matrix[:,j]=(rhs(t,increment+delta)-rhs(t,increment-delta))/(2*step)
        return matrix
    if not use_cache:
        matrix=jac(0.,np.zeros_like(origin));cache=Cache(key,state.time,tuple(map(tuple,matrix)))
    first=True;refreshes=0
    def adaptive_jac(t,increment):
        nonlocal first,cache,matrix,refreshes
        if first:first=False;return matrix
        matrix=jac(t,increment);refreshes+=1;cache=Cache(key,float(state.time+t),tuple(map(tuple,matrix)))
        return matrix
    # Always solve the original residual. The hint changes only Newton's matrix.
    sol=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,jac=adaptive_jac,rtol=tolerance,atol=tolerance*.01,max_step=duration/5,dense_output=True)
    if not sol.success:raise RuntimeError(sol.message)
    phase='quadrature'
    for t,increment in zip(sol.t,sol.y.T):evaluate(float(t),increment,False)
    def rates(t):
        dy,row=evaluate(t,sol.sol(t),False);return np.r_[dy[size+6:],row['numerical_energy_defect_rate']]
    ledgers=np.zeros(12)
    for a,b in zip(sol.t[:-1],sol.t[1:]):ledgers+=quadrature.integrate(rates,float(a),float(b),(*range(9),10),atol=1e-12*(b-a)/duration)
    y=physical(sol.y[:,-1]);y[size+6:]+=ledgers[:-1];result=replace(state,physical=tuple(y),time=state.time+duration,numerical_defect=state.numerical_defect+float(ledgers[-1]));h.validate(model,result)
    return result,dict(energy_error=h.accounted(model,result)-before,phase_calls=counts,elapsed_s=time.perf_counter()-began,cache_used=use_cache,jacobian_refreshes=refreshes,scope='Fixed-mode initial Jacobian hint with solver-requested refresh; no event localization, complete cached restart or full lifecycle adoption'),cache
