"""Distributed cable in the actual provisional supported assembly boundaries.

Uses N05's hybrid interval mechanism, not an imposed end force or rigid
receiver. Carrier/person transverse and attitude guides remain explicit.
"""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from scripts import n05_supported as initial,n05_stiff_interval as stiff,n04_model as a,artifact_json


def fixture(kind,cells,ea=250000.,viscosity=20.,partition=None):
    if kind not in ('stop','sway','brake_release'):raise ValueError('Named assembly stress case')
    if not np.isfinite(viscosity) or not 0<=viscosity<=100.:raise ValueError('Declared material viscosity')
    c=initial.reference();c['input']['cable'].update(cells=cells,ea_N=ea)
    if partition is not None:c['input']['cable']['partition']=asdict(partition)
    c['support']='Ideal carrier/person transverse and attitude guides; cable nodes free in 3D during stress run; finite receiver'
    m,env,s,locks,info=initial.initial(c);mm=m.mechanical
    fixed=tuple(i for i in locks if not 7<=i<7+3*cells)
    info['support_fixed_indices']=fixed
    env=replace(env,dissipation=replace(env.dissipation,strain_viscosity=viscosity))
    q=np.array(s.drive.q);v=np.array(s.drive.v)
    if kind=='stop':
        v[1]=-.5;v[mm.size-7]=-.5
        for i,knot in enumerate(a.w.reference_knots(mm,q[6])[1:]):v[8+3*i]=-.5*(1-knot/q[6])
    if kind=='sway':
        for i,knot in enumerate(a.w.reference_knots(mm,q[6])[1:]):q[7+3*i]+=.01*np.sin(np.pi*knot/q[6])
    s=replace(s,drive=replace(s.drive,q=tuple(map(float,q)),v=tuple(map(float,v)),isolated=True))
    caps=(0.,0.) if kind=='brake_release' else (120.,145.)
    return c,m,env,s,fixed,info,caps


def sources():
    paths=[Path(__file__),Path(initial.__file__),Path(stiff.__file__)]
    return {**a.source_manifest(),**{p.relative_to(a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def initial_energy_scale(m,env,s):
    mm=m.mechanical;q=np.array(s.drive.q);zero_gravity=replace(mm,gravity=(0.,0.,0.))
    elastic=a.w.potential(zero_gravity,q)
    return max(1.,elastic+env.potential(q)+a.w.kinetic(mm,q,np.array(s.drive.v)))


def run(kind,cells,*,duration=.5,tolerance=1e-8,maximum_step=.001,ea=250000.,viscosity=20.,budget=600.,interval=.01,jacobian_step=1e-6,method='Radau',mechanical_jacobian='finite'):
    if not 0<duration<=2. or not 0<budget<=1800.:raise ValueError('Bounded assembly investigation')
    if not .01<=interval<=.05 or abs(interval/.01-round(interval/.01))>1e-10:raise ValueError('Interval must be 10 to 50 ms in 10 ms increments')
    source=sources();start=time.perf_counter();c,m,env,s,fixed,info,caps=fixture(kind,cells,ea,viscosity);mm=m.mechanical
    base=a.energy(m,env,s);zero_gravity=replace(mm,gravity=(0.,0.,0.));q0=np.array(s.drive.q)
    elastic0=a.w.potential(zero_gravity,q0);gravity0=a.w.potential(mm,q0)-elastic0
    physical_scale=initial_energy_scale(m,env,s)
    # Gauge-independent initial mechanical storage and changes in gravity work;
    # neither chemical energy nor the arbitrary absolute gravitational datum.
    gate=1e-6+1e-5*physical_scale;events=[];intervals=[];frames=[];failure=None;initial_s=s;peak={};worst=0.
    def diagnostics(drive):
        q=np.array(drive.q);v=np.array(drive.v);force,_,_=env.springs[-1].evaluate(mm,q,v)
        row=dict(receiver_force_N=float(np.linalg.norm(force[7+3*(cells-1):7+3*cells])),person_speed_m_s=abs(float(v[mm.size-7])))
        row['energy_error_J']=abs(float(a.energy(m,env,replace(s,drive=drive))-base))
        for i,spring in enumerate(env.springs[:-1]):
            f,_,_=spring.evaluate(mm,q,v);row[f'strap_{i}_force_N']=float(np.linalg.norm(f[mm.size-8:mm.size-5]))
        return row
    def frame(state):
        q=np.asarray(state.drive.q);v=np.asarray(state.drive.v);vectors={}
        for i,spring in enumerate(env.springs):
            force,_,_=spring.evaluate(mm,q,v)
            key='receiver_force_vector_N' if i==len(env.springs)-1 else f'strap_{i}_force_vector_N'
            vectors[key]=force[7+3*(cells-1):7+3*cells].tolist() if i==len(env.springs)-1 else force[-8:-5].tolist()
        return dict(time_s=state.drive.time,q=state.drive.q,v=state.drive.v,circuit=state.drive.circuit,modes=state.modes,
            environment_heat_J=state.drive.environment_heat,brake_heat_J=state.drive.brake_heat,clutch_heat_J=state.drive.clutch_heat,
            energy_error_J=float(a.energy(m,env,state)-base),outputs={**diagnostics(state.drive),**vectors})
    def record(state):
        row=frame(state)
        if frames and abs(frames[-1]['time_s']-row['time_s'])<1e-12:frames[-1]=row
        else:frames.append(row)
    record(s)
    try:
        while s.drive.time<duration-1e-11:
            if time.perf_counter()-start>budget:raise RuntimeError('N09 assembly case review budget exceeded')
            # Output clock stays at 10 ms even with longer integration intervals.
            # This isolated disturbance has no sampled active controller.
            target=min(duration,(np.floor((s.drive.time+1e-10)/interval)+1)*interval)
            previous=s.drive.time
            times=np.arange(np.floor((previous+1e-10)/.01)+1,np.floor((target+1e-10)/.01)+1)*.01
            times=np.minimum(times,target)-previous
            s,row=stiff.advance(m,env,s,float(target-previous),fixed=fixed,clutch_capacity=caps[0],brake_capacity=caps[1],isolated=True,
                tolerance=tolerance,maximum_step=min(maximum_step,target-previous),diagnostics=diagnostics,sample_times=times,on_sample=record,jacobian_step=jacobian_step,method=method,mechanical_jacobian=mechanical_jacobian)
            intervals.append(row);worst=max(worst,abs(a.energy(m,env,s)-base),row['accepted_midpoint_diagnostic_peaks']['energy_error_J'])
            qq=np.array(s.drive.q);gravity=a.w.potential(mm,qq)-a.w.potential(zero_gravity,qq)
            physical_scale=max(physical_scale,abs(gravity-gravity0));gate=1e-6+1e-5*physical_scale
            for key,value in row['accepted_midpoint_diagnostic_peaks'].items():peak[key]=max(peak.get(key,0.),value)
            if row['event']:
                event=row['event'];events.append(dict(time_s=s.drive.time,name=event))
                if event.startswith('bms_'):s=replace(s,drive=replace(s.drive,bms_open=True))
                elif event.endswith('zero_slip'):s=a.h.project(m,s,(0 if event.startswith('clutch') else 1,),fixed)
            if s.drive.time<=previous+1e-12:
                dt=min(m.electrical.transfer.dt,duration-s.drive.time)
                s=a.h.step(m,s,dt,environment=env,fixed=fixed,clutch_capacity=caps[0],brake_capacity=caps[1],isolated=True)
            record(s)
    except Exception as error:failure=repr(error)
    return dict(kind=kind,cells=cells,ea_N=ea,viscosity_N_s=viscosity,duration_s=duration,tolerance=tolerance,maximum_step_s=maximum_step,interval_s=interval,jacobian_step=jacobian_step,method=method,mechanical_jacobian=mechanical_jacobian,
        completed=failure is None,failure=failure,conservation_pass=bool(intervals) and worst<=gate,energy_error_J=worst,energy_gate_J=gate,
        energy_audit_scope='Accepted intervals and their accepted-step/midpoint states; excludes a failed unfinished interval',
        person_descent_m=float(initial_s.drive.q[mm.size-7]-s.drive.q[mm.size-7]),peaks=peak,events=events,
        accepted_end_s=s.drive.time,frames=frames,intervals=intervals,wall_s=time.perf_counter()-start,
        input=c,model=asdict(m),environment=asdict(env),initial_state=asdict(initial_s),final_state=asdict(s),fixed_indices=fixed,
        sources=source,sources_unchanged=source==sources(),scope='Distributed supported assembly stress test; no launch, free suspension, measurement or full-N09 claim')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--kind',choices=('stop','sway','brake_release'),required=True);p.add_argument('--cells',type=int,default=8)
    p.add_argument('--interval',type=float,default=.01)
    p.add_argument('--jacobian-step',type=float,default=1e-6);p.add_argument('--method',choices=('Radau','BDF'),default='Radau')
    p.add_argument('--mechanical-jacobian',choices=('finite','held','free'),default='finite')
    p.add_argument('--duration',type=float,default=.5);p.add_argument('--tolerance',type=float,default=1e-8);p.add_argument('--maximum-step',type=float,default=.001);p.add_argument('--ea',type=float,default=250000.);p.add_argument('--viscosity',type=float,default=20.);p.add_argument('--budget',type=float,default=600.);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    r=run(args.kind,args.cells,duration=args.duration,tolerance=args.tolerance,maximum_step=args.maximum_step,ea=args.ea,viscosity=args.viscosity,budget=args.budget,interval=args.interval,jacobian_step=args.jacobian_step,method=args.method,mechanical_jacobian=args.mechanical_jacobian)
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(artifact_json.normalize(r),separators=(',',':'),allow_nan=False),encoding='utf-8')
    print({k:v for k,v in r.items() if k not in ('frames','intervals','input','model','environment','initial_state','final_state','sources')},flush=True)
    raise SystemExit(0 if r['completed'] and r['conservation_pass'] and r['sources_unchanged'] else 1)
