"""First-event integration with appended body states and explicit heat ownership.

This localizes an event; it does not silently project or select the next mode.
"""
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import explicit_friction_phase as phase,carrier_static_ports as static
from scripts import passive_rate_quadrature as quadrature,physical_increment_jacobian as jacobian,cable_geometry_monitor as geometry


def advance(model,state,duration,*,mechanical,base,heat_indices,friction_heat_indices,modes,caps,duty=0.,duty_policy=None,capacity_policy=None,
            connected=True,isolated=False,dump=False,maximum_step=1e-5,tolerance=1e-9,method='DOP853'):
    if any(type(x) not in (int,float) or not np.isfinite(x) for x in (duration,maximum_step,tolerance)) or not 0<duration<=.05 or not 0<maximum_step<=duration or not 1e-12<=tolerance<=1e-6 or method not in ('DOP853','RK45','Radau'):
        raise ValueError('Explicit bounded smooth-phase numerical settings')
    if duty_policy is not None and not callable(duty_policy):raise ValueError('Explicit continuous command callback')
    if capacity_policy is not None and not callable(capacity_policy):raise ValueError('Explicit continuous capacity callback')
    y=np.asarray(state,dtype=float);heat=np.asarray(heat_indices)
    if heat.ndim!=1 or not np.issubdtype(heat.dtype,np.integer) or len(set(heat))!=len(heat) or np.any(heat<24+6*mechanical.cells) or np.any(heat>=len(y)) or not set(friction_heat_indices).issubset(set(heat)):
        raise ValueError('Explicit unique physical heat coordinates including friction')
    switches=dict(connected=connected,isolated=isolated,dump=dump)
    def command(t,whole):return duty if duty_policy is None else duty_policy(float(t),whole.copy())
    def physical(whole,t,**extra):
        actual_caps=caps if capacity_policy is None else capacity_policy(float(t),whole.copy())
        derivative,row=phase.evaluate(model,whole,command(t,whole),actual_caps,mechanical=mechanical,base=base,friction_heat_indices=friction_heat_indices,modes=modes,**switches,**extra)
        return derivative,dict(row,active_caps=tuple(actual_caps))
    _,before=physical(y,0.)
    lock=static.Sticking(mechanical.carrier,y[:9],y[9:18],clutch=modes[0]==0,brake=modes[1]==0) if 0 in modes else None
    indices=np.arange(9) if lock is None else lock.active;n=len(indices);tail=24 if mechanical.fixed_hook is not None else 18
    origin=np.r_[y[:9][indices],y[9:18][indices],y[tail:],0.];ledger_ids=np.r_[2*n+heat-tail,len(origin)-1]
    calls=0;begin=time.perf_counter()
    def expand(z):
        q=z[:n] if lock is None else lock.expand(z[:n]);v=z[n:2*n] if lock is None else lock.mapping(z[:n])@z[n:2*n]
        return np.r_[q,v,y[18:tail],z[2*n:-1]]
    def evaluate(t,change):
        nonlocal calls
        calls+=1
        if calls>150000 or time.perf_counter()-begin>180:raise RuntimeError('Explicit-layout event evaluation budget')
        z=origin+change;whole=expand(z);whole[heat]=y[heat]
        start=2*n+24-tail;cells=mechanical.cells
        parts=(y[24:24+3*cells].reshape(cells,3),change[start:start+3*cells].reshape(cells,3))
        return z,physical(whole,t,probe=True,gradient_parts=parts)
    def rhs(t,change):
        z,(dy,row)=evaluate(t,change)
        return np.r_[z[n:2*n],dy[9:18][indices],dy[tail:],row['numerical_energy_defect_rate']]
    events=[];identities=[]
    for index,mode in enumerate(modes):
        if mode==2:continue
        def event(t,change,index=index,mode=mode):
            _,(_,row)=evaluate(t,change)
            return row['active_caps'][index]-abs(row['port_forces'][index]) if mode==0 else mode*row['slip'][index]
        event.terminal=True;event.direction=-1.;events.append(event);identities.append((index,'capacity' if mode==0 else 'zero_slip'))
    options={'jac':lambda t,z:jacobian.evaluate(rhs,t,z,origin)} if method=='Radau' else {}
    result=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,rtol=tolerance,atol=tolerance*.01,max_step=maximum_step,events=events or None,dense_output=True,**options)
    if not result.success:raise RuntimeError(result.message)
    integration_calls=calls;ledger=np.zeros(len(ledger_ids))
    closure=max(float(np.max(abs(geometry.error(mechanical,expand(origin+change))))) for change in result.y.T)
    for left,right in zip(result.t[:-1],result.t[1:]):
        ledger+=quadrature.integrate(lambda t:rhs(t,result.sol(t))[ledger_ids],float(left),float(right),tuple(range(len(heat))),atol=1e-12*(right-left)/duration)
    correction=float(max(abs(ledger-result.y[ledger_ids,-1])))
    if correction>10*tolerance:raise RuntimeError('Passive quadrature disagrees with event ledger')
    change=result.y[:,-1].copy();change[ledger_ids]=ledger;final=expand(origin+change)
    _,after=physical(final,float(result.t[-1]),probe=True)
    found=[dict(port=identities[i][0],kind=identities[i][1],time=float(values[0])) for i,values in enumerate(result.t_events or []) if len(values)]
    if not found:physical(final,float(result.t[-1]))
    return final,dict(elapsed=float(result.t[-1]),events=found,modes=modes,energy_error=float(after['accounted']+ledger[-1]-before['accounted']),numerical_defect=float(ledger[-1]),
        ledger_quadrature_correction=correction,slip=after['slip'].tolist(),port_forces=after['port_forces'].tolist(),active_caps=after['active_caps'],accepted_closure_m=closure,
        calls=calls,integration_calls=integration_calls,quadrature_calls=calls-integration_calls,accepted_steps=len(result.t)-1,nfev=result.nfev,njev=result.njev,nlu=result.nlu,wall_s=time.perf_counter()-begin,
        scope='First fixed-port event localized with explicit body/drive heat ownership; no next-mode selection or restart certificate')
