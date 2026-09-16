"""Locate first rotating Coulomb event without accepting a changed mode.

Returns a source phase endpoint and event identity. Event synchronization,
mode reselection and persistent hybrid continuation are separate operations.
"""
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import ale_port_phase as phase,carrier_static_ports as static
from scripts import passive_rate_quadrature as quadrature
from scripts import physical_increment_jacobian as increment_jacobian


def advance(m,state,duration,*,modes,caps,duty=0.,connected=True,isolated=False,dump=False,maximum_step=1e-5,tolerance=1e-9,method='DOP853'):
    if any(type(x) not in (int,float) or not np.isfinite(x) for x in (duration,maximum_step,tolerance)) or not 0<duration<=.05 or not 0<maximum_step<=duration or not 1e-12<=tolerance<=1e-6 or method not in ('DOP853','RK45','Radau'):raise ValueError('Explicit bounded smooth-phase integration settings')
    y=np.asarray(state,dtype=float);switches=dict(connected=connected,isolated=isolated,dump=dump)
    _,before=phase.evaluate(m,y,duty,caps,modes=modes,**switches)
    lock=static.Sticking(m.mechanical.carrier,y[:9],y[9:18],clutch=modes[0]==0,brake=modes[1]==0) if 0 in modes else None
    indices=np.arange(9) if lock is None else lock.active;n=len(indices);tail_start=24 if m.mechanical.fixed_hook is not None else 18
    origin=np.r_[y[:9][indices],y[9:18][indices],y[tail_start:],0.]
    begin=time.perf_counter();calls=0
    def expand(z):
        q=z[:n] if lock is None else lock.expand(z[:n]);v=z[n:2*n] if lock is None else lock.mapping(z[:n])@z[n:2*n]
        return np.r_[q,v,y[18:tail_start],z[2*n:-1]]
    def evaluate(change):
        nonlocal calls
        calls+=1
        if calls>150000 or time.perf_counter()-begin>180:raise RuntimeError('Rotating event interval budget')
        z=origin+change;whole=expand(z);whole[-9:]=y[-9:]
        start=2*n+24-tail_start;cells=m.mechanical.cells
        parts=(y[24:24+3*cells].reshape(cells,3),change[start:start+3*cells].reshape(cells,3))
        return z,phase.evaluate(m,whole,duty,caps,modes=modes,probe=True,gradient_parts=parts,**switches)
    def rhs(t,change):
        z,(dy,row)=evaluate(change)
        return np.r_[z[n:2*n],dy[9:18][indices],dy[tail_start:],row['numerical_energy_defect_rate']]
    events=[];identities=[]
    for index,mode in enumerate(modes):
        if mode==2:continue
        def event(t,change,index=index,mode=mode):
            _,(_,row)=evaluate(change)
            return caps[index]-abs(row['port_forces'][index]) if mode==0 else mode*row['slip'][index]
        event.terminal=True;event.direction=-1.;events.append(event);identities.append((index,'capacity' if mode==0 else 'zero_slip'))
    options={'jac':lambda t,z:increment_jacobian.evaluate(rhs,t,z,origin)} if method=='Radau' else {}
    result=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,rtol=tolerance,atol=tolerance*.01,max_step=maximum_step,events=events or None,dense_output=True,**options)
    if not result.success:raise RuntimeError(result.message)
    ledger=np.zeros(10)
    for left,right in zip(result.t[:-1],result.t[1:]):ledger+=quadrature.integrate(lambda t:rhs(t,result.sol(t))[-10:],float(left),float(right),tuple(range(9)),atol=1e-12*(right-left)/duration)
    correction=float(max(abs(ledger-result.y[-10:,-1])))
    if correction>10*tolerance:raise RuntimeError('Passive quadrature disagrees with event ledger')
    change=result.y[:,-1].copy();change[-10:]=ledger
    final=expand(origin+change);_,after=phase.evaluate(m,final,duty,caps,modes=modes,probe=True,**switches)
    found=[dict(port=identities[i][0],kind=identities[i][1],time=float(values[0])) for i,values in enumerate(result.t_events or []) if len(values)]
    if not found:phase.evaluate(m,final,duty,caps,modes=modes,**switches)
    # An event endpoint is not silently projected or returned as a new mode.
    return final,dict(elapsed=float(result.t[-1]),events=found,modes=modes,energy_error=float(after['accounted']+ledger[-1]-before['accounted']),numerical_defect=float(ledger[-1]),ledger_quadrature_correction=correction,slip=after['slip'].tolist(),port_forces=after['port_forces'].tolist(),calls=calls,wall_s=time.perf_counter()-begin,scope='First event localized; no next mode, synchronization or restart certificate')
