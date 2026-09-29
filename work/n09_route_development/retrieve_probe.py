"""Actual-current routed-retrieval development probe, NOT a physical route seal.

Uses the corrected annulus, real shaft ports, finite receiver, real straps and
open-frame candidate. The inlet is still the explicitly idealized fairlead;
no level-wind, launch continuity, moving clearance or mission credit is earned.
"""
import argparse,hashlib,time
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
from scripts import n05_stiff_interval as stiff,n05_mission as lifecycle,artifact_json,n09_zero_slip_join
from work.n09_route_development import supported_initial as initial
a=initial.a


def sources():
    return {**initial.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(lifecycle.__file__),Path(stiff.__file__))}}


def run(duration=1.05,cells=16,tolerance=1e-6,budget=600.,preload_derivative='held-driven-local',fixture_factory=None,source_factory=None,resume_context=None,on_boundary=None):
    if not 0<duration<=16. or not 1e-8<=tolerance<=1e-6 or preload_derivative not in ('held','held-driven-local'):raise ValueError('Bounded explicit development settings')
    provenance=sources if source_factory is None else source_factory
    before=provenance();began=time.perf_counter()
    if resume_context is None:
        c,m,e,s,fixed,report=initial.fixture(cells,open_frame=True) if fixture_factory is None else fixture_factory(cells)
        mm=m.mechanical
        s=replace(s,drive=replace(s.drive,isolated=False));start=s;base=a.energy(m,e,s)
        loads=lifecycle.port_loads(m,e,s,fixed,(120.,145.));radius=a.d.ports.radius(mm,s.drive.q[6])
        control=dict(feed_force_N=float(loads[1]/radius),released=False,preload_checked=False,isolated=False,moving_mass_kg=mm.dry_mass+mm.person_mass,
            initial_length_m=s.drive.q[6],travel_m=.05,position_gain_N_m=1000.,velocity_gain_N_s_m=900.)
        events=[]
    else:
        c,m,e,s,fixed,report,start,base,control,prior_events=resume_context
        control=dict(control);events=list(prior_events);mm=m.mechanical
        if s.drive.time>=duration-1e-11:raise ValueError('Continuation requires a future absolute horizon')
    command=lifecycle.controller(m,control,'nominal');frames=[];intervals=[];failure=None;peaks={}
    def diagnostic(d):
        return dict(energy_error_J=abs(a.energy(m,e,replace(s,drive=d))-base),
            person_displacement_m=d.q[mm.size-7]-start.drive.q[mm.size-7],carrier_displacement_m=d.q[1]-start.drive.q[1],
            person_speed_m_s=d.v[mm.size-7],carrier_speed_m_s=d.v[1],current_A=d.circuit[0],
            material_rate_m_s=d.v[6],guide_spin_rad_s=d.v[mm.guide_index])
    def save():frames.append(dict(time_s=s.drive.time,q=s.drive.q,v=s.drive.v,circuit=s.drive.circuit,
        outputs=diagnostic(s.drive),request_N=command(s.drive),modes=s.modes))
    def notify():
        if on_boundary is not None:on_boundary((c,m,e,s,fixed,report,start,base,dict(control),list(events)))
    save();notify();last_progress=-1
    try:
        while s.drive.time<duration-1e-11:
            if time.perf_counter()-began>budget:raise RuntimeError('Routed retrieval development case review budget')
            now=s.drive.time
            if now>=1.-1e-11 and not control['preload_checked']:
                load=lifecycle.port_loads(m,e,s,fixed,(120.,145.));control['preload_checked']=True;control['released']=abs(load[1])<5.
                events.append(dict(time_s=now,event='preload_pass' if control['released'] else 'preload_inhibit',brake_torque_Nm=float(load[1])))
                if not control['released']:raise RuntimeError('Actual-state preload failed; brake remains engaged')
            if now>=5.6-1e-11 and not control['isolated'] and control['released']:
                g=m.electrical.gear;mesh=g.mesh_stiffness*(s.drive.q[-2]/g.ratio-s.drive.q[-1])+g.mesh_damping*(s.drive.v[-2]/g.ratio-s.drive.v[-1])
                if abs(mesh)<1 and abs(s.drive.circuit[0])<1:
                    control['isolated']=True;events.append(dict(time_s=now,event='drive_isolated',mesh_torque_Nm=float(mesh)))
            brake=145.
            if control['released'] and 1.-1e-11<=now<5.:brake=0.
            elif control['released'] and 5.<=now<5.1:brake*=lifecycle.smooth((now-5.)/.1)
            isolated=control['isolated'];clutch=0. if isolated else 120.
            end=min(duration,now+.02,*[x for x in (1.,4.,5.,5.1,5.6) if x>now+1e-11]);dt=float(end-now)
            s,row=stiff.advance(m,e,s,dt,fixed=fixed,command=command,clutch_capacity=clutch,brake_capacity=brake,
                isolated=isolated,tolerance=tolerance,maximum_step=.001,method='BDF',mechanical_jacobian=preload_derivative if now<1. else 'finite',
                diagnostics=diagnostic,error_scale='held-guide-v1' if now<1. else 'uniform')
            intervals.append(row)
            for k,v in row['accepted_midpoint_diagnostic_peaks'].items():peaks[k]=max(peaks.get(k,0.),v)
            if row['event']:
                event=row['event'];events.append(dict(time_s=s.drive.time,event=event))
                if event.startswith('bms_'):s=replace(s,drive=replace(s.drive,bms_open=True));raise RuntimeError('Electrical trip in nominal development probe')
                if event.endswith('zero_slip'):
                    s=n09_zero_slip_join.join(m,e,s,event,(clutch,brake),fixed)
                else:
                    epsilon=min(m.electrical.transfer.dt,duration-s.drive.time)
                    if epsilon>1e-12:s=a.h.step(m,s,epsilon,environment=e,fixed=fixed,request=command(s.drive),clutch_capacity=clutch,brake_capacity=brake,isolated=isolated)
            save();notify()
            if int(s.drive.time*5)>last_progress:
                last_progress=int(s.drive.time*5);print(dict(time_s=s.drive.time,outputs=frames[-1]['outputs'],wall_s=time.perf_counter()-began),flush=True)
    except Exception as exc:failure=repr(exc)
    heat=sum(s.drive.circuit[3:])+s.drive.brake_heat+s.drive.clutch_heat+s.drive.environment_heat
    gate=1e-6+1e-5*max(1.,control['moving_mass_kg']*9.81*.05,heat)
    return dict(completed=failure is None,failure=failure,accepted_end_s=s.drive.time,duration_s=duration,
        scope=__doc__,input=c,model=asdict(m),environment=asdict(e),initial_state=asdict(start),final_state=asdict(s),
        cells=cells,tolerance=tolerance,preload_derivative=preload_derivative,control=control,events=events,peaks=peaks,energy_gate_J=gate,
        energy_passed=peaks.get('energy_error_J',float('inf'))<=gate,frames=frames,intervals=intervals,
        sources=before,sources_unchanged=before==provenance(),report=report,wall_s=time.perf_counter()-began,
        physical_route_qualified=False,mission_qualified=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--duration',type=float,default=1.05);p.add_argument('--cells',type=int,default=16)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    result=run(args.duration,args.cells);args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('input','model','environment','initial_state','final_state','frames','intervals','sources','report')},flush=True)
