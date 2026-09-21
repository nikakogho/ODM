"""Shared exact-carrier-lock integration for rotating plant state layouts.

Additional bodies may have finite-force couplings, but no inertial/rigid
constraints spanning the carrier and appended coordinates are supported.
"""
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import carrier_static_ports as static,passive_rate_quadrature as quadrature
from scripts import physical_increment_jacobian as increment_jacobian
from scripts import cable_geometry_monitor as geometry


class CapacityTransition(RuntimeError):pass


def advance(model,state,duration,*,mechanical,evaluate,heat_indices,clutch=False,brake=False,
            caps=(100.,100.),duty=0.,connected=True,isolated=False,dump=False,
            method='DOP853',maximum_step=1e-5,tolerance=1e-9,duty_policy=None):
    if type(duration) not in (int,float) or not np.isfinite(duration) or not 0<duration<=.05 or type(maximum_step) not in (int,float) or not np.isfinite(maximum_step) or not 0<maximum_step<=duration or type(tolerance) not in (int,float) or not 1e-12<=tolerance<=1e-6 or method not in ('DOP853','RK45','Radau'):
        raise ValueError('Bounded explicit numerical settings')
    if len(caps)!=2 or any(type(x) not in (int,float) or not np.isfinite(x) or x<0 for x in caps):raise ValueError('Finite nonnegative capacities')
    if duty_policy is not None and not callable(duty_policy):raise ValueError('Explicit pure continuous duty policy')
    y=np.asarray(state,dtype=float);switches=dict(connected=connected,isolated=isolated,dump=dump)
    heat=np.asarray(heat_indices)
    if heat.ndim!=1 or len(heat)==0 or not np.issubdtype(heat.dtype,np.integer) or len(set(heat))!=len(heat) or np.any(heat<24+6*mechanical.cells) or np.any(heat>=len(y)):
        raise ValueError('Explicit unique physical heat indices outside mechanical coordinates')
    def command(t,whole):return duty if duty_policy is None else duty_policy(float(t),whole.copy())
    evaluate(model,y,command(0.,y),**switches)
    lock=static.Sticking(mechanical.carrier,y[:9],y[9:18],clutch=clutch,brake=brake);n=len(lock.q)
    tail_start=24 if mechanical.fixed_hook is not None else 18
    origin=np.r_[lock.q,lock.v,y[tail_start:],0.];calls=0;began=time.perf_counter();maximum_load=np.zeros(2)
    ledger_indices=np.r_[2*n+heat-tail_start,len(origin)-1]
    def expand(z):
        q=lock.expand(z[:n]);v=lock.mapping(z[:n])@z[n:2*n]
        return np.r_[q,v,y[18:tail_start],z[2*n:-1]]
    def rhs(t,increment):
        nonlocal calls
        calls+=1
        if calls>100000 or time.perf_counter()-began>120:raise RuntimeError(f'Locked-interval evaluation budget: calls={calls}, elapsed={time.perf_counter()-began:.3f}s')
        z=origin+increment;whole=expand(z);probe=whole.copy();probe[heat]=y[heat]
        start=2*n+24-tail_start;cells=mechanical.cells
        parts=(y[24:24+3*cells].reshape(cells,3),increment[start:start+3*cells].reshape(cells,3))
        dy,row=evaluate(model,probe,command(t,probe),gradient_parts=parts,**switches)
        matrix=static.c.mass(mechanical.carrier,whole[:9]);acc,_,loads=lock.response(z[:n],z[n:2*n],dy[9:18],matrix)
        for kind,value in loads.items():
            index=0 if kind=='clutch' else 1;maximum_load[index]=max(maximum_load[index],abs(value))
            if abs(value)>caps[index]+1e-10:raise CapacityTransition(f'{kind} reaction {value} exceeds {caps[index]}; event localization required')
        return np.r_[z[n:2*n],acc,dy[tail_start:],row['numerical_energy_defect_rate']]
    options={'jac':lambda t,z:increment_jacobian.evaluate(rhs,t,z,origin)} if method=='Radau' else {}
    result=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,rtol=tolerance,atol=tolerance*.01,max_step=maximum_step,dense_output=True,**options)
    if not result.success:raise RuntimeError(result.message)
    accepted_closure=max(float(np.max(abs(geometry.error(mechanical,expand(origin+change))))) for change in result.y.T)
    integration_calls=calls;ledger=np.zeros(len(ledger_indices))
    for left,right in zip(result.t[:-1],result.t[1:]):
        ledger+=quadrature.integrate(lambda t:rhs(t,result.sol(t))[ledger_indices],float(left),float(right),tuple(range(len(heat))),atol=1e-12*(right-left)/duration)
    correction=float(max(abs(ledger-result.y[ledger_indices,-1])))
    if correction>10*tolerance:raise RuntimeError('Passive quadrature disagrees with integrated ledger')
    change=result.y[:,-1].copy();change[ledger_indices]=ledger
    final=expand(origin+change);before=evaluate(model,y,command(0.,y),**switches)[1];after=evaluate(model,final,command(duration,final),**switches)[1]
    return final,dict(energy_error=float(after['accounted']+ledger[-1]-before['accounted']),numerical_defect=float(ledger[-1]),ledger_quadrature_correction=correction,maximum_load=maximum_load.tolist(),maximum_accepted_cable_closure_m=accepted_closure,calls=calls,integration_calls=integration_calls,quadrature_calls=calls-integration_calls,accepted_steps=len(result.t)-1,nfev=result.nfev,njev=result.njev,nlu=result.nlu,elapsed_s=time.perf_counter()-began,
        scope='Fixed algebraic carrier locks only; no accepted continuation through capacity or slip transition; optional pure continuous duty policy.')
