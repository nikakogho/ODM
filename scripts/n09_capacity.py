"""Distributed payout into N06's finite end stop, then actual reversal.

One common RHS and N05 interval adapter. No guide, launch or human support
claim: carrier/person fixed, straps removed, zero gravity, free line and drum.
The finite end stop is the existing provisional N06 work/heat port.
"""
import hashlib,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import n04_model as a,n05_stiff_interval as stiff,n06_launch as launch


def sources():
    return {**launch.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def fixture(cells):
    c=launch.reference();c['input']['cable'].update(cells=cells,initial_length_m=19.74,direction=[1.,0.,0.],initial_stretch=1.,ea_N=250000.)
    c['input']['gravity_m_s2']=[0.,0.,0.];c['payout']['drag_N']=0.
    m,base,s,info=a.build(c['input']);mm=m.mechanical
    base=replace(base,springs=(),dissipation=replace(base.dissipation,strain_viscosity=20.))
    mem=dict(phase='flight',launch_exited=False)
    env=launch.Environment(base,c,mem);v=np.zeros(mm.size);v[6]=2.
    for i in range(cells):v[7+3*i]=2.*(i+1)/cells
    s=replace(s,drive=replace(s.drive,v=tuple(v),mode='free',isolated=True),modes=(None,None))
    fixed=tuple(range(6))+tuple(range(mm.size-8,mm.size-2))
    info.update(scope=__doc__,initial_speed_m_s=2.,fixture='Fresh end-stop component state, not a retained launch',receiver_active=False,launcher_active=False)
    return c,m,env,s,fixed,info


def run(cells=16,tolerance=1e-6,maximum_step=.0005,duration=.1,budget=600.):
    if cells not in (8,16,32,64) or not 0<duration<=.2 or not 0<budget<=1200:raise ValueError('Bounded capacity investigation')
    src=sources();began=time.perf_counter();c,m,env,s,fixed,info=fixture(cells);mm=m.mechanical
    origin,physical,_=a.d.interval(m,s.drive,environment=env,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=0.)
    physical(origin);initial=s;base=a.energy(m,env,s)
    gate=1e-6+1e-5*max(1.,a.w.kinetic(mm,np.asarray(s.drive.q),np.asarray(s.drive.v)))
    frames=[];intervals=[];events=[];seen=set();failure=None;worst=0.;peaks={}
    clock=np.linspace(0.,duration,101)
    def diagnostic(drive):
        q=np.asarray(drive.q);v=np.asarray(drive.v);force,heat,U=env.extra(q,v)
        return dict(energy_error_J=abs(a.energy(m,env,replace(s,drive=drive))-base),stop_force_N=abs(force[6]),
            compression_m=max(0.,q[6]-(mm.total_length-c['payout']['stop_buffer_m'])),material_speed_m_s=abs(v[6]))
    def save(state):
        hook=7+3*(cells-1)
        frames.append(dict(time_s=state.drive.time,q=state.drive.q,v=state.drive.v,
            endpoint_position_m=state.drive.q[hook:hook+3],endpoint_velocity_m_s=state.drive.v[hook:hook+3],
            environment_heat_J=state.drive.environment_heat,outputs=diagnostic(state.drive)))
    save(s)
    try:
        while s.drive.time<duration-1e-12:
            if time.perf_counter()-began>budget:raise RuntimeError('Capacity case review budget')
            now=s.drive.time;dt=min(.005,duration-now)
            roots=[('inventory_guard',lambda d:mm.total_length-.001-d.q[6],-1)]
            if 'stop_entry' not in seen:roots.append(('stop_entry',lambda d:d.q[6]-(mm.total_length-c['payout']['stop_buffer_m']),1))
            if 'reversal' not in seen:roots.append(('reversal',lambda d:d.v[6],-1))
            samples=np.clip(clock[(clock>now+1e-12)&(clock<=now+dt+1e-12)]-now,0,dt)
            s,row=stiff.advance(m,env,s,dt,fixed=fixed,clutch_capacity=0.,brake_capacity=0.,isolated=True,
                tolerance=tolerance,maximum_step=maximum_step,method='BDF',state_events=tuple(roots),
                diagnostics=diagnostic,sample_times=samples,on_sample=save)
            intervals.append(row);worst=max(worst,row['accepted_midpoint_diagnostic_peaks']['energy_error_J'])
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            if row['event']:
                name=row['event'];events.append(dict(name=name,time_s=s.drive.time));seen.add(name)
                if name not in ('stop_entry','reversal'):raise RuntimeError('Capacity outcome outside qualified interval: '+name)
            if s.drive.time<=now+1e-13:raise RuntimeError('Nonprogressing capacity root')
    except Exception as error:failure=repr(error)
    return dict(completed=failure is None,passed=failure is None and worst<=gate and {'stop_entry','reversal'}.issubset(seen),
        failure=failure,cells=cells,tolerance=tolerance,maximum_step_s=maximum_step,duration_s=duration,
        accepted_end_s=s.drive.time,energy_error_J=worst,energy_gate_J=gate,peaks=peaks,events=events,frames=frames,intervals=intervals,
        input=c,model=asdict(m),environment=asdict(env),initial_state=asdict(initial),final_state=asdict(s),package=info,
        sources=src,sources_unchanged=src==sources(),wall_s=time.perf_counter()-began,scope=__doc__)
