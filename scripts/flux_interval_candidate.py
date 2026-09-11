"""Restartable fixed-mode implicit intervals with algebraic static rotors."""
from dataclasses import replace
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import flux_split_hybrid as h,passive_rate_quadrature as quadrature


def advance(model,state,duration,*,duty=0.,clutch_capacity=0.,brake_capacity=150.,tolerance=1e-8,method='Radau',connected=True,isolated=False,dump=False):
    h.validate(model,state)
    if any(type(v) not in (int,float) or not np.isfinite(v) for v in (duration,duty,clutch_capacity,brake_capacity,tolerance)) or duration<=0 or not -1<=duty<=1 or min(clutch_capacity,brake_capacity)<0 or not 1e-12<=tolerance<=1e-3 or method not in ('Radau','BDF'):raise ValueError('Explicit finite interval and numerical controls')
    switches=dict(connected=connected,isolated=isolated,dump=dump);caps=(clutch_capacity,brake_capacity);before=h.accounted(model,state)
    chosen=h.drive.evaluate(model,state.physical,duty,caps,**switches)[1]['modes']
    if state.modes is not None and chosen!=state.modes:state=replace(state,events=(*state.events,dict(time=state.time,kind='interval_reselection',before=state.modes,after=chosen)))
    state=replace(state,modes=chosen)
    state=h.project(model,state,tuple(i for i,value in enumerate(chosen) if value==0))
    initial=np.array(state.physical);n=model.mechanical.cells;size=14+6*n;fixed=(*( (6,7) if chosen[1]==0 else ()),*( (size+2,) if chosen[0]==0 else ()));active=np.array([i for i in range(size+6) if i not in fixed]);origin=initial[active];gi=int(np.where(active==14)[0][0]);began=time.perf_counter();phase='integration';counts=dict(integration=0,quadrature=0)
    def physical(increment):
        y=initial.copy();y[active]=origin+increment
        if chosen[0]==0:y[size+2]=y[7]/h.drive.rigid.reel.geometry(model.mechanical,y[6])['radius']
        return y
    def evaluate(t,increment,probe):
        counts[phase]+=1
        if counts[phase]>50000 or time.perf_counter()-began>90:raise RuntimeError(f'Interval budget: phase={phase}, time={t}, counts={counts}')
        parts=(initial[14:14+3*n].reshape(n,3),increment[gi:gi+3*n].reshape(n,3))
        return h.drive.evaluate(model,physical(increment),duty,caps,selected=chosen,event_probe=probe,gradient_parts=parts,**switches)
    def rhs(t,increment):return evaluate(t,increment,True)[0][active]
    def jac(t,increment):
        matrix=np.zeros((len(active),len(active)))
        for j,index in enumerate(active):
            step=1e-6*max(1.,abs(initial[index]+increment[j]));delta=np.zeros_like(increment);delta[j]=step
            matrix[:,j]=(rhs(t,increment+delta)-rhs(t,increment-delta))/(2*step)
        return matrix
    sol=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,jac=jac,rtol=tolerance,atol=tolerance*.01,max_step=duration/5,dense_output=True)
    if not sol.success:raise RuntimeError(sol.message)
    phase='quadrature'
    for t,increment in zip(sol.t,sol.y.T):evaluate(float(t),increment,False)
    def rates(t):
        dy,row=evaluate(t,sol.sol(t),False);return np.r_[dy[size+6:],row['numerical_energy_defect_rate']]
    ledgers=np.zeros(12)
    for a,b in zip(sol.t[:-1],sol.t[1:]):ledgers+=quadrature.integrate(rates,float(a),float(b),(*range(9),10),atol=1e-12*(b-a)/duration)
    y=physical(sol.y[:,-1]);y[size+6:]+=ledgers[:-1]
    result=replace(state,physical=tuple(y),time=state.time+duration,numerical_defect=state.numerical_defect+float(ledgers[-1]));h.validate(model,result)
    return result,dict(energy_error=h.accounted(model,result)-before,phase_calls=counts,intervals=len(sol.t)-1,elapsed_s=time.perf_counter()-began,scope='Fixed clutch/brake modes; accepted nodes and quadrature checked, no mode-event localization or automatic switch schedule')
