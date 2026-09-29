"""Guided useful-motion lifecycle over N04-owned state; no launch credit."""
import argparse,hashlib,json,time,math
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import n05_supported as fixture,n05_stiff_interval as stiff,n05_qualification as qualification,artifact_json
a=fixture.a


def smooth(u):
    u=max(0.,min(1.,u));return 10*u**3-15*u**4+6*u**5


def mode_name(modes):
    static=tuple(i for i,k in enumerate(modes) if k==0)
    return 'both' if len(static)==2 else 'clutch' if static==(0,) else 'brake' if static==(1,) else 'free'


def port_loads(m,env,s,fixed,caps):
    matrix,mobility,incidence,acc,target=a.h.system(m,s.drive,env,fixed)
    modes=a.h.select(m,s.drive,caps,known_zero=tuple(i for i,k in enumerate(s.modes or ()) if k==0),environment=env,fixed=fixed)
    row=a.h.modes.fixed_mode(mobility,incidence.T@acc-target,np.eye(2),np.ones(2),np.zeros((2,2)),np.asarray(caps),np.asarray(caps),np.zeros(2),modes)
    if row is None:raise ValueError('No admissible force certificate')
    return row['forces']


def controller(m,control,case):
    def command(s):
        t=s.time;feed=control['feed_force_N']
        if case=='failed_preload':return 0.
        if t<1.:return float(feed*smooth(t/.5))
        if not control['released']:return feed
        if t>=5.1:return float(feed*(1-smooth((t-5.1)/.5)))
        u=max(0.,min(1.,(t-1.)/3.));travel=control['travel_m'];target=control['initial_length_m']-travel*smooth(u)
        velocity=travel*(30*u**2-60*u**3+30*u**4)/3 if 0<u<1 else 0.
        accel=travel*(60*u-180*u**2+120*u**3)/9 if 0<u<1 else 0.
        # Command force is conjugate to paid material length, not carrier Y.
        # With constant target, -C * length_rate is mechanically dissipative.
        return float(feed-control['moving_mass_kg']*accel-control['position_gain_N_m']*(s.q[6]-target)
            -control['velocity_gain_N_s_m']*(s.v[6]+velocity))
    return command


def sources():
    return {**qualification.sources(),'scripts/n05_mission.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def pack(config,m,env,s,control,case,numerics,base):
    # The inner legacy schedule is metadata required by its strict envelope;
    # the source-bound controller/config below owns actual actuation on resume.
    schedule=[dict(time=0.,request=0.,clutch_capacity=config['clutch_capacity_Nm'],brake_capacity=config['brake_capacity_Nm'],isolated=False)]
    payload=dict(schema='n05-mission-restart-v1',config=config,controller=control,case=case,numerics=numerics,sources=sources(),
        actuation_owner='n05_mission.controller and controller phase memory, not the inner legacy placeholder schedule',
        runtime=a.restart.pack(m,env,s,schedule,dt=m.electrical.transfer.dt,energy_reference=base))
    return dict(payload=payload,sha256=a.restart.digest(payload))


def unpack(path):
    p=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=a.restart.unique)
    if set(p)!={'payload','sha256'} or a.restart.digest(p['payload'])!=p['sha256']:raise ValueError('Mission restart integrity')
    p=p['payload']
    if p['schema']!='n05-mission-restart-v1' or p['sources']!=sources():raise ValueError('Mission restart source contract')
    m,env,s,_,_,base=a.restart.unpack(a.restart.canonical(p['runtime']));check,checkenv,_,fixed,info=fixture.initial(p['config'],m.numerical_backend)
    if check!=m or checkenv!=env:raise ValueError('Mission model/config disagreement')
    control=p['controller']
    for key in ('released','isolated','preload_checked'):
        if type(control[key]) is not bool:raise ValueError('Explicit boolean phase memory')
    if control['released'] and (not control['preload_checked'] or s.drive.time<1.):raise ValueError('Impossible release history')
    if control['isolated'] and (not control['released'] or s.drive.time<5.6):raise ValueError('Impossible isolation history')
    for value in control['verification'].values():a.d.finite(value,'verification accumulator',nonnegative=True)
    return p['config'],m,env,s,fixed,info,p['controller'],p['case'],p['numerics'],base


def run(output,*,case='nominal',duration=None,tolerance=1e-7,outer_step=.02,maximum_step=.005,resume=None,config=None,budget=1200.):
    if output.exists():raise ValueError('Fresh output required')
    if case not in ('nominal','failed_preload','weak_brake'):raise ValueError('Known N05 case')
    if not 0<outer_step<=.05 or not 1e-10<=tolerance<=1e-6:raise ValueError('Bounded numerical settings')
    output.mkdir(parents=True);before=sources();began=time.perf_counter()
    if resume:
        config,m,env,s,fixed,info,control,case,numerics,base=unpack(resume)
        tolerance=numerics['tolerance'];outer_step=numerics['outer_step'];maximum_step=numerics['maximum_step']
    else:
        config=fixture.reference() if config is None else config;m,env,s,fixed,info=fixture.initial(config)
        load=port_loads(m,env,s,fixed,(config['clutch_capacity_Nm'],config['brake_capacity_Nm']))
        radius=float(a.d.ports.radius(m.mechanical,s.drive.q[6]))
        control=dict(released=False,isolated=False,preload_checked=False,initial_carrier_y_m=float(s.drive.q[1]),initial_person_y_m=float(s.drive.q[m.mechanical.size-7]),
            initial_length_m=float(s.drive.q[6]),position_gain_N_m=1000.,velocity_gain_N_s_m=900.,
            moving_mass_kg=m.mechanical.dry_mass+m.mechanical.person_mass,feed_force_N=float(load[1]/radius),travel_m=config['person_target_travel_m'],events=[],
            verification=dict(peak_current_A=0.,peak_hold_speed_m_s=0.,maximum_energy_error_J=0.),numerical_rejections=[])
        numerics=dict(tolerance=tolerance,outer_step=outer_step,maximum_step=maximum_step);base=a.energy(m,env,s)
    duration=(16. if case=='nominal' else 2. if case=='failed_preload' else 6.) if duration is None else duration
    if duration<=s.drive.time or duration>60:raise ValueError('Future bounded mission horizon')
    command=controller(m,control,case);frames=[];intervals=[];checkpoints=[];error=None;last_progress=-1.
    def frame():
        q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);mm=m.mechanical
        _,_,_,points,_=a.w.kinematics(mm,q);tensions=np.maximum(0.,np.linalg.norm(np.diff(points,axis=0),axis=1)/(q[6]/mm.cells)-1)*mm.ea
        return dict(time=s.drive.time,q=s.drive.q,v=s.drive.v,circuit=s.drive.circuit,person_y_m=q[mm.size-7],person_speed_m_s=v[mm.size-7],
            person_travel_m=q[mm.size-7]-control['initial_person_y_m'],line_tensions_N=tensions.tolist(),request_N=command(s.drive),
            modes=s.modes,released=control['released'],isolated=control['isolated'],energy_error_J=a.energy(m,env,s)-base,
            clutch_heat_J=s.drive.clutch_heat,brake_heat_J=s.drive.brake_heat,environment_heat_J=s.drive.environment_heat,projection_work_J=s.projection_work)
    frames.append(frame())
    def checkpoint(name):
        path=output/(name+'.json');path.write_text(a.restart.canonical(pack(config,m,env,s,control,case,numerics,base)),encoding='utf-8');checkpoints.append(path.name)
    try:
        while s.drive.time<duration-1e-11:
            if time.perf_counter()-began>budget:raise RuntimeError('N05 declared 20 minute mission review budget reached')
            now=s.drive.time
            if now>=1.-1e-11 and not control['preload_checked']:
                loads=port_loads(m,env,s,fixed,(config['clutch_capacity_Nm'],config['brake_capacity_Nm']))
                control['preload_checked']=True;control['released']=abs(float(loads[1]))<5.
                control['events'].append(dict(time=now,kind='preload_pass' if control['released'] else 'preload_inhibited',brake_reaction_Nm=float(loads[1])))
                checkpoint('preload-boundary')
            if now>=5.6-1e-11 and not control['isolated'] and control['released']:
                g=m.electrical.gear;mesh=g.mesh_stiffness*(s.drive.q[-2]/g.ratio-s.drive.q[-1])+g.mesh_damping*(s.drive.v[-2]/g.ratio-s.drive.v[-1])
                if abs(mesh)<1. and abs(s.drive.circuit[0])<1.:
                    control['isolated']=True;control['events'].append(dict(time=now,kind='drive_isolated',mesh_torque_Nm=float(mesh)));checkpoint('isolation-boundary')
            cap=config['brake_capacity_Nm']
            if control['released'] and 1.-1e-11<=now<5.:cap=0.
            elif control['released'] and 5.<=now<5.1:cap*=smooth((now-5.)/.1)
            if case=='weak_brake' and now>=5.6-1e-11:cap=20.
            clutch=0. if control['isolated'] else config['clutch_capacity_Nm']
            next_time=min(duration,now+outer_step,*[x for x in (1.,4.,5.,5.1,5.6) if x>now+1e-11])
            if next_time-now<1e-12:raise RuntimeError('Unresolvable mission clock boundary')
            trial_duration=float(next_time-now)
            for attempt in range(12):
                try:
                    candidate,row=stiff.advance(m,env,s,trial_duration,fixed=fixed,command=command,
                        clutch_capacity=clutch,brake_capacity=cap,isolated=control['isolated'],tolerance=tolerance,maximum_step=min(maximum_step,trial_duration))
                    break
                except (ValueError,RuntimeError) as rejected:
                    text=str(rejected)
                    if not (text.startswith('Ledger quadrature refinement budget') or text=='RK stage outside bus voltage domain') or trial_duration/2<1e-7:raise
                    control['numerical_rejections'].append(dict(time=now,duration=trial_duration,reason=text))
                    trial_duration/=2
            else:raise RuntimeError('Temporal rejection budget exhausted; state not advanced')
            s=candidate
            control['verification']['peak_current_A']=max(control['verification']['peak_current_A'],row['accepted_midpoint_peak_current_A'])
            if control['isolated']:control['verification']['peak_hold_speed_m_s']=max(control['verification']['peak_hold_speed_m_s'],row['accepted_midpoint_peak_person_speed_m_s'])
            row['end_time']=s.drive.time;intervals.append(row)
            if row['event']:
                event=row['event'];control['events'].append(dict(time=s.drive.time,kind=event))
                if event.startswith('bms_'):s=replace(s,drive=replace(s.drive,bms_open=True))
                elif event.endswith('zero_slip'):
                    index=0 if event.startswith('clutch') else 1;s=a.h.project(m,s,(index,),fixed)
                    modes=list(s.modes);modes[index]=0;s=replace(s,modes=tuple(modes),drive=replace(s.drive,mode=mode_name(modes)))
                # Existing event-bracketed explicit join resolves the tiny
                # right-hand neighbourhood instead of waiving a capacity gate.
                epsilon=min(m.electrical.transfer.dt,duration-s.drive.time)
                if epsilon>1e-12:s=a.h.step(m,s,epsilon,environment=env,fixed=fixed,request=command(s.drive),
                    clutch_capacity=clutch,brake_capacity=cap,isolated=control['isolated'])
            frames.append(frame())
            control['verification']['maximum_energy_error_J']=max(control['verification']['maximum_energy_error_J'],abs(frames[-1]['energy_error_J']))
            if int(s.drive.time)!=last_progress:
                last_progress=int(s.drive.time);print(dict(time=s.drive.time,travel=frames[-1]['person_travel_m'],speed=frames[-1]['person_speed_m_s'],current=s.drive.circuit[0],energy=frames[-1]['energy_error_J'],wall_s=time.perf_counter()-began),flush=True)
        checkpoint('final-restart')
    except Exception as exc:
        error=repr(exc);print(dict(failure=error,time=s.drive.time),flush=True);checkpoint('failure-restart')
    last=frames[-1];max_energy=max(control['verification']['maximum_energy_error_J'],max(abs(x['energy_error_J']) for x in frames))
    # Prospective N-output-v1 physical-work scale, not total battery capacity.
    work_scale=max(1.,control['moving_mass_kg']*9.81*config['person_target_travel_m'],sum(s.drive.circuit[3:])+s.drive.brake_heat+s.drive.clutch_heat+s.drive.environment_heat)
    hold=[f for f in frames if f['isolated']]
    checks=dict(completed=error is None,energy=max_energy<=1e-6+1e-5*work_scale,
        current=control['verification']['peak_current_A']<=100.,sources_unchanged=before==sources())
    if case=='nominal':checks.update(released=control['released'],isolated=control['isolated'],position=abs(last['person_travel_m']-.5)<=.01,
        no_electrical_trip=not any(x['kind'].startswith('bms_') for x in control['events']),
        hold_duration=control['isolated'] and s.drive.time-next((x['time'] for x in control['events'] if x['kind']=='drive_isolated'),s.drive.time)>=10.-1e-9,
        hold_speed=control['isolated'] and control['verification']['peak_hold_speed_m_s']<=.005)
    if case=='failed_preload':checks.update(inhibited=not control['released'],no_motion=max(abs(f['person_travel_m']) for f in frames)<.001)
    if case=='weak_brake':checks.update(detected_descent=last['person_travel_m']<.5-.01)
    report=dict(case=case,passed=all(checks.values()),checks=checks,error=error,final_time=s.drive.time,elapsed_s=time.perf_counter()-began,
        maximum_energy_error_J=max_energy,energy_gate_J=1e-6+1e-5*work_scale,maximum_current_A=control['verification']['peak_current_A'],
        final_person_travel_m=last['person_travel_m'],controller=control,numerics=numerics,checkpoints=checkpoints,
        source_manifest=before,initial_equilibrium=info,
        scope='Guided one-line reduced useful-motion slice. Ideal guides, rigid person, annulus store, provisional components, exact-state continuous controller. Not free suspension, launch, sensor validation or final N05 seal.')
    for name,obj in [('config',config),('summary',report),('frames',frames),('intervals',intervals)]:
        (output/f'{name}.json').write_text(artifact_json.dumps(obj),encoding='utf-8')
    print({k:v for k,v in report.items() if k not in ('source_manifest','initial_equilibrium','controller')},flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=('nominal','failed_preload','weak_brake'),default='nominal')
    p.add_argument('--duration',type=float);p.add_argument('--tolerance',type=float,default=1e-7);p.add_argument('--outer-step',type=float,default=.02)
    p.add_argument('--maximum-step',type=float,default=.005);p.add_argument('--resume',type=Path);p.add_argument('--config',type=Path);args=p.parse_args()
    report=run(args.output,case=args.case,duration=args.duration,tolerance=args.tolerance,outer_step=args.outer_step,maximum_step=args.maximum_step,resume=args.resume,
        config=None if args.config is None else json.loads(args.config.read_text(encoding='utf-8')))
    raise SystemExit(0 if report['passed'] else 1)
