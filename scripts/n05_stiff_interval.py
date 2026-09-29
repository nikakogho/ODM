"""Bounded Radau adapter over the SAME variational electrical RHS.

Returns at the first detected port/electrical event. The caller must perform
mode reselection; no failed interval is silently continued as a nominal path.
"""
import time
from dataclasses import replace
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n04_model as a,physical_increment_jacobian as jac,passive_rate_quadrature as quadrature


def advance(m,env,state,duration,*,fixed=(),request=0.,clutch_capacity=120.,brake_capacity=145.,isolated=False,tolerance=1e-8,maximum_step=.002,command=None,state_events=(),diagnostics=None,sample_times=(),on_sample=None,jacobian_step=1e-6,method='Radau'):
    if not 0<duration<=.05+1e-12 or not 1e-11<=tolerance<=1e-6 or not 0<maximum_step<=.05:raise ValueError('Bounded stiff interval settings')
    if method not in ('Radau','BDF') or not 1e-8<=jacobian_step<=1e-3:raise ValueError('Explicit stiff method and physical derivative scale required')
    sample_times=np.asarray(sample_times,dtype=float)
    if sample_times.ndim!=1 or not np.all(np.isfinite(sample_times)) or np.any(sample_times<0) or np.any(sample_times>duration) or np.any(np.diff(sample_times)<=0):raise ValueError('Ordered finite interval-relative sample times required')
    if len(sample_times) and not callable(on_sample):raise ValueError('Sample callback required')
    caps=(clutch_capacity,brake_capacity);known=() if state.modes is None else tuple(i for i,k in enumerate(state.modes) if k==0)
    if command is not None and not callable(command):raise ValueError('Pure explicit controller callback required')
    selected=a.h.select(m,state.drive,caps,known_zero=known,environment=env,fixed=fixed)
    static=tuple(i for i,k in enumerate(selected) if k==0)
    mode='both' if len(static)==2 else 'clutch' if static==(0,) else 'brake' if static==(1,) else 'free'
    start=replace(state.drive,mode=mode)
    def friction(q,v):
        f=np.zeros(m.mechanical.size);heat=np.zeros(2)
        for i,kind in enumerate(('clutch','brake')):
            if selected[i] in (-1,1):
                incidence=a.d.ports.incidence(m.mechanical,q,kind);speed=float(incidence@v)
                f-=incidence*selected[i]*caps[i];heat[i]=caps[i]*max(0.,selected[i]*speed)
        return f,heat
    origin,physical,finish=a.d.interval(m,start,request=request,clutch_capacity=caps[0],brake_capacity=caps[1],isolated=isolated,
        friction=friction,environment=env,_event_probe=True,fixed=fixed)
    began=time.perf_counter();calls=0;n=physical.coordinate_count
    def rhs(t,change):
        nonlocal calls
        calls+=1
        if calls>100000 or time.perf_counter()-began>120:raise RuntimeError('Stiff interval review budget exceeded')
        actual=origin+change
        return physical(actual,request_override=None if command is None else command(finish(actual,t,check=False)))
    events=[];names=[]
    # Optional lifecycle roots use the same dense physical state, not replay
    # interpolation. The caller owns the event transition and its energy.
    for name,callback,direction in state_events:
        if not isinstance(name,str) or not callable(callback) or direction not in (-1,0,1):raise ValueError('Explicit lifecycle event contract')
        def event(t,change,callback=callback):return float(callback(finish(origin+change,t,check=False)))
        event.terminal=True;event.direction=direction;events.append(event);names.append(name)
    for i,kind in enumerate(('clutch','brake')):
        if selected[i]==0:
            def event(t,change,kind=kind,i=i):
                rhs(t,change);return caps[i]-abs(physical.last_reactions[kind])
        elif selected[i] in (-1,1):
            def event(t,change,kind=kind,i=i):
                s=finish(origin+change,t,check=False);value=selected[i]*float(a.d.ports.incidence(m.mechanical,np.asarray(s.q),kind)@np.asarray(s.v))
                return max(value,1e-14) if t==0 else value
        else:continue
        event.terminal=True;event.direction=-1;events.append(event);names.append(kind+'_capacity' if selected[i]==0 else kind+'_zero_slip')
    circuit=m.electrical.gear.circuit
    if not isolated and not start.bms_open:
        for name,sign,limit in (('bms_discharge',1.,circuit.discharge_limit),('bms_charge',-1.,circuit.charge_limit)):
            def event(t,change,sign=sign,limit=limit):
                y=origin+change;ib=(y[2*n+2]-y[2*n+1])/circuit.battery_resistance;return limit-sign*ib
            event.terminal=True;event.direction=-1;events.append(event);names.append(name)
    initial_dump=start.circuit[1]>=circuit.dump_voltage
    def dump_event(t,change):
        value=(origin+change)[2*n+1]-circuit.dump_voltage
        return value if initial_dump else -value
    dump_event.terminal=True;dump_event.direction=-1;events.append(dump_event);names.append('dump_switch')
    solution=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,rtol=tolerance,atol=tolerance*.01,
        max_step=min(maximum_step,duration),dense_output=True,events=events,
        jac=lambda t,y:jac.evaluate(rhs,t,y,origin,jacobian_step))
    if not solution.success:raise RuntimeError(solution.message)
    elapsed=float(solution.t[-1]);final=origin+solution.y[:,-1]
    heat_indices=np.r_[np.arange(2*n+3,2*n+10),np.arange(len(origin)-3,len(origin))]
    ledger=np.zeros(len(heat_indices))
    for left,right in zip(solution.t[:-1],solution.t[1:]):
        if right==left:continue  # Terminal event at the initial state: zero work.
        ledger+=quadrature.integrate(lambda t:rhs(t,solution.sol(t))[heat_indices],float(left),float(right),tuple(range(len(heat_indices))),atol=1e-11*(right-left)/max(elapsed,1e-30))
    correction=float(np.max(abs((origin[heat_indices]+ledger)-final[heat_indices])))
    if correction>10*tolerance:raise RuntimeError('Independent heat quadrature disagrees with stiff solver')
    final[heat_indices]=origin[heat_indices]+ledger;end=replace(state,drive=finish(final,elapsed),modes=selected)
    event=next((name for name,values in zip(names,solution.t_events) if len(values)),None)
    if event is None:a.h.fixed_check(m,end.drive,caps,selected,env,fixed)
    before=a.energy(m,env,state);after=a.energy(m,env,end)
    sampled=[finish(origin+z,float(t),check=False) for t,z in zip(solution.t,solution.y.T)]
    sampled += [finish(origin+solution.sol((left+right)/2),float((left+right)/2),check=False) for left,right in zip(solution.t[:-1],solution.t[1:])]
    current_peak=max(abs(s.circuit[0]) for s in sampled)
    person_speed_peak=max(abs(s.v[m.mechanical.size-7]) for s in sampled)
    peaks={}
    if diagnostics is not None:
        for sample in sampled:
            for key,value in diagnostics(sample).items():
                if not np.isfinite(value):raise ValueError('Finite diagnostic required')
                peaks[key]=max(peaks.get(key,0.),abs(float(value)))
    # Observation only: no extra solver boundaries, extrapolation past a root,
    # or mode changes. End samples use the independently audited heat ledger;
    # interior samples use Radau's dense physical state, not linear replay.
    for t in sample_times:
        if t<=elapsed:
            sample=end if t==elapsed else replace(state,drive=finish(origin+solution.sol(float(t)),float(t),check=False),modes=selected)
            on_sample(sample)
    return end,dict(event=event,completed_interval=event is None,duration_s=elapsed,calls=calls,steps=len(solution.t)-1,
        nfev=solution.nfev,njev=solution.njev,nlu=solution.nlu,elapsed_s=time.perf_counter()-began,method=method,jacobian_step=jacobian_step,
        heat_quadrature_correction_J=correction,energy_error_J=after-before,selected_modes=selected,
        accepted_midpoint_peak_current_A=current_peak,accepted_midpoint_peak_person_speed_m_s=person_speed_peak,
        accepted_midpoint_diagnostic_peaks=peaks)
