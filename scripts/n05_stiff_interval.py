"""Bounded Radau adapter over the SAME variational electrical RHS.

Returns at the first detected port/electrical event. The caller must perform
mode reselection; no failed interval is silently continued as a nominal path.
"""
import time
from dataclasses import replace
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scripts.n09_initialized_bdf import InitializedBDF
from scripts import n04_model as a,physical_increment_jacobian as jac,passive_rate_quadrature as quadrature
from scripts import n09_ledger_quadrature as global_quadrature


class HeatConsistencyError(RuntimeError):
    def __init__(self,correction,limit,tolerance,calls,nfev,njev):
        super().__init__(f'Independent heat quadrature disagrees with stiff solver: error={correction:.12g} J, limit={limit:.12g} J')
        self.audit=dict(accepted=False,heat_error_J=correction,heat_limit_J=limit,tolerance=tolerance,calls=calls,nfev=nfev,njev=njev)


class EvaluationBudget:
    """One interval INCLUDING rejected retries; accounting, not accuracy gates.

    Cheap electrical/heat derivatives do not perform a mechanical mass solve.
    Keep the original expensive-call limit, bound all calls separately, and
    retain the original 120 s wall limit. Counts remain visible in receipts.
    """
    def __init__(self,wall_s=120.,mechanics_limit=100000,total_limit=2000000):
        self.began=time.perf_counter();self.wall_s=wall_s
        self.mechanics_limit=mechanics_limit;self.total_limit=total_limit
        self.counts=dict(mechanics=0,rates=0,ledger=0)

    def consume(self,kind,phase,t):
        if kind not in self.counts:raise ValueError('Named evaluation cost class required')
        self.counts[kind]+=1
        if (self.counts['mechanics']>self.mechanics_limit or sum(self.counts.values())>self.total_limit
            or time.perf_counter()-self.began>self.wall_s):
            raise RuntimeError(f'Stiff interval review budget exceeded: phase={phase}, counts={self.counts}, trial_time={t}')


def advance(m,env,state,duration,*,heat_refinements=1,**kwargs):
    """Retry only heat inconsistency, preserving the original requested gate.

Rejected attempts never advance physical state or invoke sample callbacks.
All attempts share the existing 120-second interval review budget.
"""
    if type(heat_refinements) is not int or not 0<=heat_refinements<=2:raise ValueError('Bounded heat refinement count')
    requested=kwargs.get('tolerance',1e-8);limit=10*requested;began=time.perf_counter();attempts=[];budget=EvaluationBudget()
    for attempt in range(heat_refinements+1):
        tolerance=requested*10.**(-attempt)
        if tolerance<1e-11:raise RuntimeError('Heat refinement exceeds declared solver tolerance range')
        remaining=120-(time.perf_counter()-began)
        if remaining<=0:raise RuntimeError('Combined stiff-interval retry review budget exceeded')
        try:
            end,row=_advance(m,env,state,duration,**{**kwargs,'tolerance':tolerance},heat_error_limit=limit,wall_budget=remaining,_budget=budget)
        except HeatConsistencyError as error:
            attempts.append(error.audit)
            if attempt==heat_refinements:raise
            continue
        row['accepted_attempt_calls']=row['calls'];row['calls']+=sum(a['calls'] for a in attempts)
        row['numerical_attempts']=[*attempts,dict(accepted=True,tolerance=tolerance,heat_limit_J=limit,heat_error_J=row['heat_quadrature_correction_J'])]
        row['requested_tolerance']=requested;row['elapsed_s']=time.perf_counter()-began
        row['evaluation_counts_including_retries']=budget.counts.copy()
        return end,row


def _advance(m,env,state,duration,*,fixed=(),request=0.,clutch_capacity=120.,brake_capacity=145.,isolated=False,tolerance=1e-8,maximum_step=.002,command=None,state_events=(),diagnostics=None,sample_times=(),on_sample=None,jacobian_step=1e-6,method='Radau',ledger_method='global',heat_error_limit=1e-7,wall_budget=120.,mechanical_jacobian='finite',error_scale='uniform',_budget=None,capacity_release=None):
    if not 0<duration<=.05+1e-12 or not 1e-11<=tolerance<=1e-6 or not 0<maximum_step<=.05:raise ValueError('Bounded stiff interval settings')
    if method not in ('Radau','BDF') or not 1e-8<=jacobian_step<=1e-3:raise ValueError('Explicit stiff method and physical derivative scale required')
    if ledger_method not in ('global','legacy'):raise ValueError('Explicit ledger quadrature method')
    if mechanical_jacobian not in ('finite','fixed-bank','held','held-local','held-driven-local','free','held-pose-cable','held-pose-structured','brake-only-local','brake-only-branch'):raise ValueError('Explicit mechanical derivative method')
    if mechanical_jacobian=='held-local' and (not isolated or command is not None):raise ValueError('Held-local derivative requires isolated command-free scope')
    if error_scale not in ('uniform','held-guide-v1','free-guide-v1','brake-guide-v1'):raise ValueError('Explicit numerical error scale')
    if (m.drive_loss is not None or m.mesh_contact is not None or m.thermal is not None or m.physical_brake or m.dump is not None or m.inverter is not None) and (mechanical_jacobian not in ('finite','fixed-bank') or error_scale!='uniform'):raise ValueError('N10 constitutive models require finite or fixed-bank derivative and uniform error scale')
    if m.dump is not None and state.drive.circuit[1]>=m.electrical.gear.circuit.maximum_bus_voltage:raise ValueError('Cannot advance a retained bus-overvoltage boundary')
    if m.caliper_bank is not None and min(a.d.bank_law.pressure_margins(m.caliper_bank,state.drive.bank_state))<=1e-6:raise ValueError('Cannot advance a retained caliper-bank pressure boundary')
    if (m.thermal is not None or m.physical_brake) and capacity_release is not None:raise ValueError('Specialized capacity-release helper is not qualified for N10 capacity changes')
    sample_times=np.asarray(sample_times,dtype=float)
    if sample_times.ndim!=1 or not np.all(np.isfinite(sample_times)) or np.any(sample_times<0) or np.any(sample_times>duration) or np.any(np.diff(sample_times)<=0):raise ValueError('Ordered finite interval-relative sample times required')
    if len(sample_times) and not callable(on_sample):raise ValueError('Sample callback required')
    caps=(clutch_capacity,brake_capacity);known=() if state.modes is None else tuple(i for i,k in enumerate(state.modes) if k==0)
    if command is not None and not callable(command):raise ValueError('Pure explicit controller callback required')
    if capacity_release is None:
        selected=a.h.select(m,state.drive,caps,known_zero=known,environment=env,fixed=fixed)
    else:
        from scripts import n09_capacity_release as release
        selected=release.select(m,env,state,capacity_release,caps,fixed)
    static=tuple(i for i,k in enumerate(selected) if k==0)
    mode='both' if len(static)==2 else 'clutch' if static==(0,) else 'brake' if static==(1,) else 'free'
    start=replace(state.drive,mode=mode)
    def friction(q,v,stage):
        actual_caps=a.d.capacity_limits(m,stage.thermal_energy,caps,stage.pneumatic_state,stage.bank_state)
        f=np.zeros(m.mechanical.size);heat=np.zeros(2)
        for i,kind in enumerate(('clutch','brake')):
            if selected[i] in (-1,1):
                incidence=a.d.ports.incidence(m.mechanical,q,kind);speed=float(incidence@v)
                f-=incidence*selected[i]*actual_caps[i];heat[i]=actual_caps[i]*max(0.,selected[i]*speed)
        return f,heat
    origin,physical,finish=a.d.interval(m,start,request=request,clutch_capacity=caps[0],brake_capacity=caps[1],isolated=isolated,
        state_friction=friction,environment=env,_event_probe=True,fixed=fixed)
    began=time.perf_counter();calls=0;ledger_calls=0;n=physical.coordinate_count;phase='integration'
    budget=EvaluationBudget(wall_s=wall_budget) if _budget is None else _budget
    def count(kind,t):
        nonlocal calls
        calls+=1
        budget.consume(kind,phase,t)
    def rhs(t,change,_rates_only=False):
        count('rates' if _rates_only else 'mechanics',t)
        actual=origin+change
        return physical(actual,request_override=None if command is None else command(finish(actual,t,check=False)),_rates_only=_rates_only)
    prepared=None;free_derivative=None;brake_derivative=None
    bank_columns=None
    if mechanical_jacobian=='fixed-bank':
        from scripts import n10_fixed_bank_jacobian as bank_jacobian
        bank_columns=bank_jacobian.mechanical_columns(m,physical,origin,fixed)
    if mechanical_jacobian in ('brake-only-local','brake-only-branch'):
        if mechanical_jacobian=='brake-only-branch':from scripts import n09_brake_branch_tangent as brake_tangent
        else:from scripts import n09_brake_only_tangent as brake_tangent
        if not isolated or command is not None or selected!=(2,0):raise ValueError('Open clutch, isolated drive and held brake required')
        brake_derivative=brake_tangent.Prepared(m,env,start,fixed)
    if mechanical_jacobian in ('held','held-local','held-driven-local'):
        from scripts import n09_held_tangent as tangent
        if tangent.applicable(m,env,start,fixed):prepared=tangent.Prepared(m,env,start,fixed)
        if mechanical_jacobian=='held-local' and prepared is None:raise ValueError('Held-local derivative scope not satisfied')
        if mechanical_jacobian=='held-driven-local' and prepared is None:raise ValueError('Driven held derivative scope not satisfied')
    if mechanical_jacobian=='free' and isolated and command is None and caps==(0.,0.):
        from scripts import n09_free_tangent as free_tangent
        if free_tangent.applicable(m,env,start,fixed):free_derivative=free_tangent.Derivative(m,env,start,fixed)
    if mechanical_jacobian in ('held-pose-cable','held-pose-structured'):
        if mechanical_jacobian=='held-pose-cable':from scripts import n09_free_pose_cable_tangent as pose_tangent
        else:from scripts import n09_free_pose_structured as pose_tangent
        if not isolated or command is not None or selected not in ((0,0),(2,0)):raise ValueError('Held-material, no slipping clutch or active command required')
        free_derivative=pose_tangent.Derivative(m,env,start,fixed,caps)
    def derivative(t,z):
        if bank_columns is not None:
            return bank_jacobian.evaluate(rhs,lambda t,z:rhs(t,z,_rates_only=True),t,z,
                physical.derivative_steps(origin+z,jacobian_step),bank_columns)
        if brake_derivative is not None:
            return brake_derivative.evaluate(m,env,finish(origin+z,t,check=False),fixed,initial_dump,before_contact=lambda:count('rates',t))
        if mechanical_jacobian=='held-driven-local':
            from scripts import n09_driven_held_block as driven
            def electrical(t,z):
                count('rates',t);actual=origin+z
                return physical.electrical_rates(actual,request_override=None if command is None else command(finish(actual,t,check=False)))
            return driven.evaluate(m,env,finish(origin+z,t,check=False),fixed,prepared,t,z,origin,electrical,jacobian_step,before_contact=lambda:count('rates',t))
        if mechanical_jacobian=='held-local':
            from scripts import n09_held_block as block
            return block.evaluate(m,env,finish(origin+z,t,check=False),fixed,prepared,initial_dump,before_contact=lambda:count('rates',t))
        if mechanical_jacobian=='held-pose-structured':return free_derivative.evaluate(t,z,origin,jacobian_step,before_call=lambda time:count('mechanics',time),before_rate=lambda time:count('rates',time))
        if free_derivative is not None:return free_derivative.evaluate(t,z,origin,jacobian_step,before_call=lambda time:count('mechanics',time))
        if prepared is None:
            if m.physical_brake:return jac.evaluate(rhs,t,z,origin,jacobian_step,absolute_steps=physical.derivative_steps(origin+z,jacobian_step))
            return jac.evaluate(rhs,t,z,origin,jacobian_step)
        result=jac.evaluate(lambda t,x:rhs(t,x,_rates_only=True),t,z,origin,jacobian_step)
        drive=finish(origin+z,t,check=False);_,K,C=tangent.mechanical_blocks(m,env,drive,fixed,prepared,before_contact=lambda:count('rates',t))
        result[n:2*n,:n]=K;result[n:2*n,n:2*n]=C;result[n:2*n,2*n]=prepared.current_column
        return result
    events=[];names=[]
    if m.caliper_bank is not None:
        for i in range(m.caliper_bank.supply.count+1):
            def pressure_event(t,change,i=i):
                stage=finish(origin+change,t,check=False)
                return a.d.bank_law.pressure_margins(m.caliper_bank,stage.bank_state)[i]
            pressure_event.terminal=True;pressure_event.direction=-1;events.append(pressure_event)
            names.append('bank_manifold_overpressure' if i==0 else f'bank_caliper_{i-1}_overpressure')
    # Optional lifecycle roots use the same dense physical state, not replay
    # interpolation. The caller owns the event transition and its energy.
    for name,callback,direction in state_events:
        if not isinstance(name,str) or not callable(callback) or direction not in (-1,0,1):raise ValueError('Explicit lifecycle event contract')
        def event(t,change,callback=callback):return float(callback(finish(origin+change,t,check=False)))
        event.terminal=True;event.direction=direction;events.append(event);names.append(name)
    for i,kind in enumerate(('clutch','brake')):
        if selected[i]==0:
            def event(t,change,kind=kind,i=i):
                rhs(t,change);stage=finish(origin+change,t,check=False)
                return a.d.capacity_limits(m,stage.thermal_energy,caps,stage.pneumatic_state,stage.bank_state)[i]-abs(physical.last_reactions[kind])
        elif selected[i] in (-1,1):
            def event(t,change,kind=kind,i=i):
                s=finish(origin+change,t,check=False);value=selected[i]*float(a.d.ports.incidence(m.mechanical,np.asarray(s.q),kind)@np.asarray(s.v))
                return max(value,1e-14) if t==0 else value
        elif selected[i]==2 and a.d.activation_margin(m,start,caps,i) is not None:
            def event(t,change,i=i):
                stage=finish(origin+change,t,check=False)
                value=a.d.activation_margin(m,stage,caps,i)
                # An exactly flat cutoff has no capacity: only a genuinely
                # negative margin activates. Avoid a root at every flat zero.
                return max(value,1e-14) if t==0 or value==0 else value
        else:continue
        event.terminal=True;event.direction=-1;events.append(event)
        names.append(kind+('_capacity' if selected[i]==0 else '_activation' if selected[i]==2 else '_zero_slip'))
    circuit=m.electrical.gear.circuit
    if m.inverter is not None and not physical.inverter_state.powered and not isolated:
        sign=physical.inverter_state.diode_sign
        if sign:
            def diode_event(t,change,sign=sign):
                y=origin+change;value=sign*y[2*n]
                if value!=0:return value
                if t==0:return 1e-14
                stage=finish(y,t,check=False)
                gap=y[2*n+1]+m.inverter.forward_drop_V+sign*circuit.kt*stage.v[-2]
                return -gap/m.inverter.resistance_ohm if gap>0 else 1e-14
            name='diode_zero_current'
        else:
            def diode_event(t,change):
                y=origin+change;stage=finish(y,t,check=False)
                value=y[2*n+1]+m.inverter.forward_drop_V-abs(circuit.kt*stage.v[-2])
                return 1e-14 if value==0 else value
            name='diode_turn_on'
        diode_event.terminal=True;diode_event.direction=-1;events.append(diode_event);names.append(name)
    if not isolated and not physical.bms_open:
        for name,sign,limit in (('bms_discharge',1.,circuit.discharge_limit),('bms_charge',-1.,circuit.charge_limit)):
            def event(t,change,sign=sign,limit=limit):
                y=origin+change;ib=(y[2*n+2]-y[2*n+1])/circuit.battery_resistance;return limit-sign*ib
            event.terminal=True;event.direction=-1;events.append(event);names.append(name)
        for name,sign,boundary in (('bms_full',-1.,circuit.full_voltage),('bms_empty',1.,circuit.empty_voltage)):
            def event(t,change,sign=sign,boundary=boundary):
                value=sign*((origin+change)[2*n+2]-boundary)
                # Exact zero current at a bound is not an outward crossing.
                return 1e-14 if value==0 else value
            event.terminal=True;event.direction=-1;events.append(event);names.append(name)
    initial_dump=start.circuit[1]>=circuit.dump_voltage if m.dump is None else physical.dump_state.active
    if m.dump is None or (physical.dump_state.fault=='none' and not physical.dump_state.thermal_tripped):
        dump_boundary=m.dump.off_voltage_V if m.dump is not None and initial_dump else circuit.dump_voltage
        def dump_event(t,change):
            value=(origin+change)[2*n+1]-dump_boundary
            return value if initial_dump else -value
        dump_event.terminal=True;dump_event.direction=-1;events.append(dump_event)
        names.append('dump_switch' if m.dump is None else 'dump_off' if initial_dump else 'dump_on')
    if m.dump is not None and m.dump.thermal_hysteresis_K is not None:
        tripped=physical.dump_state.thermal_tripped
        thermal_boundary=m.thermal.shutdown_K[3]-(m.dump.thermal_hysteresis_K if tripped else 0.)
        def dump_thermal_event(t,change):
            stored=(origin+change)[physical.thermal_start+3]
            temperature=m.thermal.ambient_K+stored/m.thermal.capacity_J_K[3]
            value=(temperature-thermal_boundary)*(1 if tripped else -1)
            return 1e-14 if value==0 else value
        dump_thermal_event.terminal=True;dump_thermal_event.direction=-1;events.append(dump_thermal_event)
        names.append('dump_thermal_recover' if tripped else 'dump_thermal_trip')
    if m.dump is not None:
        def bus_limit(t,change):return circuit.maximum_bus_voltage-(origin+change)[2*n+1]
        bus_limit.terminal=True;bus_limit.direction=-1;events.append(bus_limit);names.append('bus_overvoltage')
    absolute_tolerance=tolerance*.01
    if error_scale=='held-guide-v1':
        from scripts.n09_error_scales import held_guide
        absolute_tolerance=held_guide(m,env,start,fixed,origin,tolerance)
    elif error_scale=='free-guide-v1':
        from scripts.n09_free_error_scales import allocate
        absolute_tolerance=allocate(m,env,start,fixed,origin,tolerance)
    elif error_scale=='brake-guide-v1':
        from scripts.n09_brake_error_scales import allocate
        absolute_tolerance=allocate(m,env,start,fixed,origin,tolerance)
    solver=InitializedBDF if method=='BDF' else method
    solution=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=solver,rtol=tolerance,atol=absolute_tolerance,
        max_step=min(maximum_step,duration),dense_output=True,events=events,
        jac=derivative)
    if not solution.success:raise RuntimeError(solution.message)
    elapsed=float(solution.t[-1]);final=origin+solution.y[:,-1]
    event=next((name for name,values in zip(names,solution.t_events) if len(values)),None)
    if event in ('dump_thermal_trip','dump_thermal_recover'):
        # solve_ivp's root finder has an absolute seconds tolerance (~1e-15).
        # Very small test thermal masses turn that into a visible temperature
        # residual. Refine the SAME dense polynomial, within its accepted
        # integration step, rather than enlarging the temperature/energy gate.
        poly=solution.sol.interpolants[-1]
        elapsed=float(brentq(lambda t:dump_thermal_event(t,solution.sol(t)),float(poly.t_old),float(poly.t),xtol=np.nextafter(0.,1.),rtol=4*np.finfo(float).eps))
        solution.t[-1]=elapsed;solution.y[:,-1]=solution.sol(elapsed)
        final=origin+solution.y[:,-1]
    boundary_correction=0.
    thermal_boundary_correction=0.
    if event in ('dump_thermal_trip','dump_thermal_recover'):
        index=physical.thermal_start+3;old=float(final[index]);capacity=m.thermal.capacity_J_K[3]
        old_temperature=m.thermal.ambient_K+old/capacity
        if abs(old_temperature-thermal_boundary)>64*np.finfo(float).eps*max(1.,thermal_boundary):raise RuntimeError('Dump thermal root insufficiently localized')
        final[index]=(thermal_boundary-m.thermal.ambient_K)*capacity
        thermal_boundary_correction=float(final[index]-old)
    if event=='diode_zero_current':
        old_current=float(final[2*n])
        if abs(old_current)>1e-6 or .5*circuit.inductance*old_current**2>1e-12:raise RuntimeError('Diode current root insufficiently localized')
        boundary_correction=-.5*circuit.inductance*old_current**2;final[2*n]=0.
    if event=='diode_turn_on':
        stage=finish(final,elapsed,check=False);boundary=abs(circuit.kt*stage.v[-2])-m.inverter.forward_drop_V
        old_bus=float(final[2*n+1])
        if abs(old_bus-boundary)>64*np.finfo(float).eps*max(1.,boundary):raise RuntimeError('Diode voltage onset insufficiently localized')
        boundary_correction=.5*circuit.bus_capacity*(boundary-old_bus)*(boundary+old_bus);final[2*n+1]=boundary
    if event in ('bms_full','bms_empty'):
        boundary=circuit.full_voltage if event=='bms_full' else circuit.empty_voltage
        old_ocv=float(final[2*n+2])
        if abs(old_ocv-boundary)>64*np.finfo(float).eps*max(1.,boundary):raise RuntimeError('Battery root not localized to floating-point boundary')
        boundary_correction=.5*circuit.chemical_capacity*(boundary-old_ocv)*(boundary+old_ocv)
        final[2*n+2]=boundary
    if event=='bus_overvoltage':
        boundary=circuit.maximum_bus_voltage;old_bus=float(final[2*n+1])
        if abs(old_bus-boundary)>64*np.finfo(float).eps*boundary:raise RuntimeError('Bus root not localized to floating-point boundary')
        boundary_correction=.5*circuit.bus_capacity*(boundary-old_bus)*(boundary+old_bus)
        final[2*n+1]=boundary
    heat_indices=physical.ledger_indices
    positive_indices=physical.ledger_positive_indices
    ledger=np.zeros(len(heat_indices));quadrature_info={};phase='heat_quadrature'
    def rates(t):
        nonlocal calls,ledger_calls
        calls+=1;ledger_calls+=1
        budget.consume('ledger',phase,t)
        actual=origin+solution.sol(t)
        return physical.ledger_rates(actual,request_override=None if command is None else command(finish(actual,t,check=False)))
    if elapsed and ledger_method=='global':
        ledger,quadrature_info=global_quadrature.integrate_segments(rates,np.unique(solution.t),positive_indices,atol=1e-11)
    elif elapsed:
        for left,right in zip(solution.t[:-1],solution.t[1:]):
            if right==left:continue
            ledger+=quadrature.integrate(rates,float(left),float(right),positive_indices,atol=1e-11*(right-left)/elapsed)
    correction=float(np.max(abs((origin[heat_indices]+ledger)-final[heat_indices])))
    if correction>heat_error_limit:raise HeatConsistencyError(correction,heat_error_limit,tolerance,calls,solution.nfev,solution.njev)
    final[heat_indices]=origin[heat_indices]+ledger;end=replace(state,drive=finish(final,elapsed),modes=selected)
    if event in ('bms_full','bms_empty','bms_charge','bms_discharge'):
        # A topology transition only: retain current, bus, gas and mechanics.
        end=replace(end,drive=replace(end.drive,bms_open=True))
    if event in ('dump_on','dump_off'):
        end=replace(end,drive=replace(end.drive,dump_state=replace(end.drive.dump_state,active=event=='dump_on')))
    if event in ('dump_thermal_trip','dump_thermal_recover'):
        memory=replace(end.drive.dump_state,thermal_tripped=event=='dump_thermal_trip',active=False)
        memory=a.d.dump_law.select(m.dump,memory,end.drive.circuit[1],circuit.dump_voltage,thermal_boundary,m.thermal.shutdown_K[3])
        end=replace(end,drive=replace(end.drive,dump_state=memory))
    if event in ('diode_zero_current','diode_turn_on'):
        sign=0 if event=='diode_zero_current' else -1 if end.drive.v[-2]>0 else 1
        end=replace(end,drive=replace(end.drive,inverter_state=replace(end.drive.inverter_state,diode_sign=sign)))
    thermal_error=float(np.max(abs(a.d.thermal_balance(m,end.drive)-a.d.thermal_balance(m,start)),initial=0.))
    if thermal_error>heat_error_limit:raise HeatConsistencyError(thermal_error,heat_error_limit,tolerance,calls,solution.nfev,solution.njev)
    pneumatic_mass_error=0.
    if m.pneumatic is not None:
        pneumatic_mass_error=abs(sum(end.drive.pneumatic_state[i]-start.pneumatic_state[i] for i in (0,2,6)))
        if pneumatic_mass_error>1e-10:raise RuntimeError('Pneumatic mass balance failed')
    if m.caliper_bank is not None:
        pneumatic_mass_error=abs(a.d.bank_law.mass_accounted(m.caliper_bank,end.drive.bank_state)-a.d.bank_law.mass_accounted(m.caliper_bank,start.bank_state))
        if pneumatic_mass_error>1e-10:raise RuntimeError('Caliper-bank mass balance failed')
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
        mechanical_jacobian=mechanical_jacobian if (free_derivative is not None or prepared is not None or brake_derivative is not None or bank_columns is not None) else 'finite',error_scale=error_scale,
        absolute_tolerance=np.asarray(absolute_tolerance).tolist(),
        heat_quadrature_correction_J=correction,thermal_partition_error_J=thermal_error,pneumatic_mass_error_kg=pneumatic_mass_error,heat_quadrature=quadrature_info,ledger_method=ledger_method,ledger_calls=ledger_calls,energy_error_J=after-before,selected_modes=selected,capacity_release=capacity_release,
        electrical_boundary_correction_J=boundary_correction,
        thermal_boundary_correction_J=thermal_boundary_correction,
        accepted_midpoint_peak_current_A=current_peak,accepted_midpoint_peak_person_speed_m_s=person_speed_peak,
        accepted_midpoint_diagnostic_peaks=peaks)
