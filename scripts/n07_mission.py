"""Continuous reduced launch-to-lift mission, preserving N06's actual state.

Carrier/person launch cradles become unilateral vertical contacts. Transverse
and attitude guides remain explicit. This is not free suspension or N13.
"""
import argparse,hashlib,json,time,copy
from dataclasses import dataclass,replace,asdict
from pathlib import Path
import numpy as np
from scripts import n06_launch as launch,n05_stiff_interval as stiff,artifact_json
a=launch.a


def smooth(u):
    u=max(0.,min(1.,u));return 10*u**3-15*u**4+6*u**5


def reference():
    return dict(schema='n07-mission-v1',floor_stiffness_N_m=500000.,floor_damping_N_s_m=1500.,
        slack_speed_m_s=.35,slack_minimum_speed_m_s=.025,slack_velocity_gain_N_s_m=250.,taut_detection_force_N=5.,preload_start_force_N=8.,preload_duration_s=2.,
        preload_force_factor=1.04,position_gain_N_m=1000.,velocity_gain_N_s_m=900.,
        maximum_command_force_N=2500.,
        lift_m=.5,lift_duration_s=3.,settle_s=1.5,stop_speed_m_s=.001,stop_window_s=1.,stop_timeout_s=12.,decision_sample_s=.02,
        brake_rise_s=.1,unload_s=.5,brake_sample_s=.005,
        clutch_capacity_Nm=120.,brake_capacity_Nm=145.,hold_s=10.5,
        scope='Rigid person, ideal transverse/attitude guides, unilateral launch cradles; one-cell slack/material reduction and exact-state feedback')


def validate_config(c):
    if set(c)-{'support_mode'}!=set(reference()) or c['schema']!='n07-mission-v1':raise ValueError('Exact N07 contract')
    if c.get('support_mode','guided') not in ('guided','free-after-transfer'):raise ValueError('Explicit support mode required')
    for key,value in c.items():
        if key not in ('schema','scope','support_mode'):a.mp.positive_mass(value)


def constraints(m,c,phase):
    """Release guides, not body state, after supported load transfer/settling."""
    mode=c.get('support_mode','guided')
    if mode not in ('guided','free-after-transfer'):raise ValueError('Explicit support mode required')
    if phase not in ('slack','preload','settle','lift','stop','brake_transfer','unload','hold'):raise ValueError('Known mission phase required')
    if mode=='free-after-transfer' and phase not in ('slack','preload','settle'):return ()
    n=m.mechanical.size
    return (0,2,3,4,5,n-8,n-6,n-5,n-4,n-3)


def strap_observations(m,base,q,v):
    result=[]
    for spring in base.springs:
        if {spring.a.body,spring.b.body}!={'upper','person'}:continue
        x,A=a.e.point(m.mechanical,q,spring.a);y,B=a.e.point(m.mechanical,q,spring.b)
        delta=y-x;length=float(np.linalg.norm(delta));rate=float(delta@(B-A)@v/length)
        load=max(0.,spring.stiffness*(length-spring.rest)+spring.damping*rate) if length>spring.rest else 0.
        result.append(dict(end_a_m=x.tolist(),end_b_m=y.tolist(),length_m=length,tension_N=load,rest_m=spring.rest))
    return result


@dataclass(frozen=True)
class Environment:
    launch_environment: object
    config: dict
    floor: dict

    @property
    def mechanical(self):return self.launch_environment.mechanical

    def contacts(self,q,v):
        mm=self.mechanical;forces=np.zeros(mm.size);heat=0.;potential=0.;loads={}
        for name,index in (('carrier',1),('person',mm.size-7)):
            penetration=self.floor[name]-q[index];load=0.
            if penetration>0:
                elastic=self.config['floor_stiffness_N_m']*penetration
                load=max(0.,elastic-self.config['floor_damping_N_s_m']*v[index])
                forces[index]+=load;heat+=(load-elastic)*(-v[index]);potential+=.5*self.config['floor_stiffness_N_m']*penetration**2
            loads[name]=float(load)
        return forces,float(heat),float(potential),loads

    def __call__(self,q,v):
        f,h=self.launch_environment(q,v);extra,heat,_,_=self.contacts(q,v);return f+extra,h+heat

    def potential(self,q):return self.launch_environment.potential(q)+self.contacts(q,np.zeros(self.mechanical.size))[2]


def join(c,m,base_env,s,memory,mission_config):
    validate_config(mission_config)
    available=mission_config['slack_minimum_speed_m_s']*mission_config['slack_velocity_gain_N_s_m']
    if mission_config['taut_detection_force_N']>=available:raise ValueError('Unreachable take-up/preload threshold at zero speed')
    if memory['phase']!='retained':raise ValueError('Weight transfer requires actual retained receiver')
    mm=m.mechanical;velocity=np.asarray(s.drive.v);q=np.asarray(s.drive.q)
    if mm.gravity[0]!=0 or mm.gravity[2]!=0 or mm.gravity[1]>=0:raise ValueError('This supported slice requires vertical downward gravity')
    relative=float(a.d.ports.incidence(mm,q,'clutch')@velocity)
    if abs(relative)>1e-8:raise ValueError('Drive synchronization not complete; no velocity projection allowed')
    floor=dict(carrier=float(q[1]),person=float(q[mm.size-7]))
    env=Environment(launch.Environment(base_env,c,memory),mission_config,floor)
    fixed=constraints(m,mission_config,'slack')
    if env.contacts(q,velocity)[2]!=0:raise ValueError('Support join must not introduce potential energy')
    return env,fixed,dict(phase='slack',phase_start=s.drive.time,initial_person_y_m=float(q[mm.size-7]),
        initial_material_m=float(q[6]),floor=floor,feed_N=(mm.dry_mass+mm.person_mass+.5*mm.density*q[6])*mm.gravity[1],
        target_length_m=None,lift_start_length_m=None,lift_distance_m=None,isolated=False,
        decision_origin_s=s.drive.time,decision_index=0,quiet_stop_s=0.,
        events=[dict(time=s.drive.time,kind='zero_slip_drive_engagement',relative_speed_rad_s=relative)],
        verification=dict(peak_current_A=0.,peak_hold_speed_m_s=0.,maximum_energy_error_J=0.))


def command(m,env,control):
    c=env.config
    def evaluate(s):
        phase=control['phase'];elapsed=s.time-control['phase_start'];q=np.asarray(s.q);v=np.asarray(s.v)
        if phase=='slack':
            _,_,_,points,_=a.w.kinematics(m.mechanical,q);separation=float(np.sum(np.linalg.norm(np.diff(points,axis=0),axis=1)))
            excess=q[6]-separation;target=-min(c['slack_speed_m_s'],max(c['slack_minimum_speed_m_s'],2*excess))
            force=-env.launch_environment.config['payout']['drag_N']+c['slack_velocity_gain_N_s_m']*(target-v[6])
        elif phase=='preload':
            start=c['preload_start_force_N'];target=-start+(c['preload_force_factor']*control['feed_N']+start)*smooth(elapsed/c['preload_duration_s'])
            force=target-c['velocity_gain_N_s_m']*v[6]
        elif phase in ('settle','lift','stop'):
            target=control['target_length_m'];rate=0.
            if phase=='lift':
                u=max(0.,min(1.,elapsed/c['lift_duration_s']));travel=control['lift_distance_m']
                target=control['lift_start_length_m']-travel*smooth(u)
                rate=-travel*(30*u**2-60*u**3+30*u**4)/c['lift_duration_s'] if 0<u<1 else 0.
            force=control['feed_N']-c['position_gain_N_m']*(q[6]-target)-c['velocity_gain_N_s_m']*(v[6]-rate)
        elif phase=='brake_transfer':force=control['feed_N']
        elif phase=='unload':force=control['feed_N']*(1-smooth(elapsed/c['unload_s']))
        else:force=0.
        return float(max(-c['maximum_command_force_N'],min(c['maximum_command_force_N'],force)))
    return evaluate


def sources():
    names=('scripts/n07_mission.py',)
    return {**launch.sources(),**{name:hashlib.sha256((a.restart.ROOT/name).read_bytes()).hexdigest() for name in names}}


def motion_diagnostics(m,env,s):
    result=launch.loads(m,env.launch_environment,s)
    # Include material speed and all unrestrained translating bodies. A single
    # instantaneous velocity zero can be the turning point of an oscillation.
    result['handover_speed_m_s']=max(abs(s.v[1]),abs(s.v[m.mechanical.size-7]),abs(s.v[6]),result['hook_speed_m_s'])
    if env.config.get('support_mode')=='free-after-transfer':
        n=m.mechanical.size;v=np.asarray(s.v);q=np.asarray(s.q)
        w1=a.w.rotation(q[3:6])[1]@v[3:6];w2=a.w.rotation(q[n-5:n-2])[1]@v[n-5:n-2]
        result['maximum_body_angular_speed_rad_s']=float(max(np.linalg.norm(w1),np.linalg.norm(w2)))
        result['handover_speed_m_s']=max(result['handover_speed_m_s'],float(np.linalg.norm(v[:3])),float(np.linalg.norm(v[n-8:n-5])),.5*result['maximum_body_angular_speed_rad_s'])
    return result


def decision_tick(control,now,period):
    next_time=control['decision_origin_s']+control['decision_index']*period
    if now<next_time-1e-11:return False,next_time
    control['decision_index']+=1
    following=control['decision_origin_s']+control['decision_index']*period
    if now>=following-1e-11:raise RuntimeError('Missed controller decision tick')
    return True,following


def pack(c,m,base_env,s,memory,control,mission_config,base,numerics):
    inner=launch.pack(c,m,base_env,s,memory,'hit',numerics,base)
    payload=dict(schema='n07-continuation-v1',sources=sources(),mission_config=mission_config,controller=control,launch_state=inner)
    return dict(payload=payload,sha256=a.restart.digest(payload))


def unpack(path):
    obj=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=a.restart.unique)
    if set(obj)!={'payload','sha256'} or a.restart.digest(obj['payload'])!=obj['sha256']:raise ValueError('N07 restart integrity')
    p=obj['payload']
    if set(p)!={'schema','sources','mission_config','controller','launch_state'} or p['schema']!='n07-continuation-v1' or p['sources']!=sources():raise ValueError('N07 restart source/schema contract')
    inner=p['launch_state']
    if set(inner)!={'payload','sha256'} or a.restart.digest(inner['payload'])!=inner['sha256']:raise ValueError('Embedded physical restart integrity')
    raw=inner['payload']
    if raw['schema']!='n06-owned-state-v2' or raw['sources']!=launch.sources():raise ValueError('Embedded source contract')
    m,base_env,s,_,_,base=a.restart.unpack(a.restart.canonical(raw['runtime']));c=raw['config'];memory=raw['memory'];mc=p['mission_config'];control=p['controller']
    check,checkenv,_,_,_=launch.initial(c,m.numerical_backend)
    if m!=check or base_env!=checkenv:raise ValueError('Restart model/input disagreement')
    validate_config(mc)
    if control['phase'] not in ('slack','preload','settle','lift','stop','brake_transfer','unload','hold') or not 2<=control['phase_start']<=s.drive.time:raise ValueError('Restart phase clock')
    if type(control['isolated']) is not bool or (control['phase']=='hold' and not control['isolated']):raise ValueError('Restart isolation history')
    if type(control['decision_index']) is not int or control['decision_index']<0 or not np.isfinite(control['decision_origin_s']):raise ValueError('Restart decision clock')
    a.d.finite(control['quiet_stop_s'],'persistent stop window',nonnegative=True)
    if set(control['floor'])!={'carrier','person'} or not all(np.isfinite(x) for x in control['floor'].values()):raise ValueError('Persistent support geometry')
    for value in control['verification'].values():a.d.finite(value,'persistent verification',nonnegative=True)
    mm=m.mechanical;fixed=constraints(m,mc,control['phase'])
    env=Environment(launch.Environment(base_env,c,memory),mc,control['floor'])
    return c,m,base_env,s,memory,mc,control,env,fixed,base,raw['numerics']


def run(output,*,from_launch=None,case='hit',duration=40.,tolerance=1e-7,maximum_step=.002,outer_step=.02,config=None,budget=1800.,resume=None):
    if output.exists():raise ValueError('Fresh output required')
    if not 0<duration<=60 or not 1e-10<=tolerance<=1e-6 or not 0<outer_step<=.05:raise ValueError('Bounded mission settings')
    output.mkdir(parents=True);manifest=sources();began=time.perf_counter();mc=reference() if config is None else config
    if from_launch is None and resume is None:
        launch_report=launch.run(output/'launch',case=case)
        if not launch_report['numerical_pass']:raise ValueError('Launch must be numerically valid before continuation')
        from_launch=output/'launch'
    if resume:
        c,m,base_env,s,memory,mc,control,env,fixed,base,numerics=unpack(resume)
        tolerance=numerics['tolerance'];maximum_step=numerics['maximum_step'];outer_step=numerics['outer_step'];prehistory=control['prehistory']
    else:
        c,m,base_env,s,_,info,memory,actual_case,_,base=launch.unpack(from_launch/'final-restart.json')
        raw=json.loads((from_launch/'frames.json').read_text(encoding='utf-8'));launch_summary=json.loads((from_launch/'summary.json').read_text(encoding='utf-8'))
        if not launch_summary['numerical_pass']:raise ValueError('No continuation from a failed numerical launch')
        join_digest=a.restart.digest(asdict(s));prehistory=dict(source=str(from_launch.resolve()),state_sha256=join_digest,
            frames_sha256=hashlib.sha256((from_launch/'frames.json').read_bytes()).hexdigest(),first_time=raw[0]['time'],join_time=s.drive.time)
        if memory['phase']!='retained':
            result=dict(passed=True,case=actual_case,outcome='loading_inhibited',checks=dict(no_load_transfer=True,launch_numerical_pass=True),
                final_time_s=s.drive.time,prehistory=prehistory,source_manifest=manifest,scope='Miss/failure prevents drive/weight-transfer mission; no claim of safe projectile recovery')
            (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True);return result
        env,fixed,control=join(c,m,base_env,s,memory,mc)
        if a.restart.digest(asdict(s))!=join_digest:raise RuntimeError('Join reset physical state')
        control['prehistory']=prehistory
        numerics=dict(tolerance=tolerance,maximum_step=maximum_step,outer_step=outer_step)
    if duration<=s.drive.time:raise ValueError('Future mission horizon')
    controller=command(m,env,control)
    frames=[];intervals=[];checkpoints=[];rejections=[];error=None;last=-1
    def frame():
        q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);loads=launch.loads(m,env.launch_environment,s.drive);supports=env.contacts(q,v)[3]
        return dict(time=s.drive.time,q=s.drive.q,v=s.drive.v,circuit=s.drive.circuit,phase=control['phase'],
            person_travel_m=float(q[m.mechanical.size-7]-control['initial_person_y_m']),person_speed_m_s=float(v[m.mechanical.size-7]),
            loads=loads,support_N=supports,request_N=controller(s.drive),isolated=control['isolated'],
            energy_error_J=a.energy(m,env,s)+memory['released_energy_J']-base,brake_heat_J=s.drive.brake_heat,
            clutch_heat_J=s.drive.clutch_heat,environment_heat_J=s.drive.environment_heat,
            fixed_coordinates=list(constraints(m,mc,control['phase'])),support_mode=mc.get('support_mode','guided'),
            straps=strap_observations(m,base_env,q,v))
    def checkpoint(name):
        (output/(name+'.json')).write_text(a.restart.canonical(pack(c,m,base_env,s,memory,control,mc,base,numerics)),encoding='utf-8');checkpoints.append(name+'.json')
    def phase(name):
        control['phase']=name;control['phase_start']=s.drive.time;control['events'].append(dict(time=s.drive.time,kind=name));checkpoint(name+'-boundary')
    frames.append(frame());checkpoint('join-boundary')
    try:
        while s.drive.time<duration-1e-11:
            if time.perf_counter()-began>budget:raise RuntimeError('N07 declared 30 minute mission review budget reached')
            now=s.drive.time;elapsed=now-control['phase_start'];p=control['phase'];q=np.asarray(s.drive.q);v=np.asarray(s.drive.v)
            if memory['phase']!='retained':raise RuntimeError('Receiver lost; nominal mission rejected')
            decide,next_decision=decision_tick(control,now,mc['decision_sample_s'])
            if decide and p=='slack' and launch.loads(m,env.launch_environment,s.drive)['endpoint_tension_N']>=mc['taut_detection_force_N']:
                phase('preload')
            elif decide and p=='preload':
                support=env.contacts(q,v)[3]
                if max(support.values())<5. and q[1]>=env.floor['carrier']-1e-5 and q[m.mechanical.size-7]>=env.floor['person']-1e-5:
                    control['target_length_m']=float(q[6]);phase('settle')
                elif elapsed>8.:raise RuntimeError('Configured preload failed to transfer full weight within eight seconds')
            elif p=='settle' and elapsed>=mc['settle_s']-1e-11:
                travel=mc['lift_m']-(q[m.mechanical.size-7]-control['initial_person_y_m'])
                if not 0<travel<.75:raise RuntimeError('Preload produced inadmissible lift target')
                control['lift_start_length_m']=float(q[6]);control['lift_distance_m']=float(travel)
                control['target_length_m']=float(q[6]-travel);phase('lift')
            elif p=='lift' and elapsed>=mc['lift_duration_s']-1e-11:phase('stop')
            elif decide and p=='stop':
                if elapsed>=mc['settle_s']-1e-11 and control['quiet_stop_s']>=mc['stop_window_s']-1e-11:phase('brake_transfer')
                elif elapsed>=mc['stop_timeout_s']:raise RuntimeError('Stop did not achieve sustained low-motion brake handover')
            elif p=='brake_transfer' and elapsed>=mc['brake_rise_s']-1e-11:phase('unload')
            elif decide and p=='unload' and elapsed>=mc['unload_s']-1e-11:
                g=m.electrical.gear;mesh=g.mesh_stiffness*(q[-2]/g.ratio-q[-1])+g.mesh_damping*(v[-2]/g.ratio-v[-1])
                if abs(mesh)<1. and abs(s.drive.circuit[0])<1.:
                    control['isolated']=True;phase('hold')
                elif elapsed>2.:raise RuntimeError('Drive failed actual-current/mesh unloading guard')
            elif p=='hold' and elapsed>=mc['hold_s']-1e-11:break
            now=s.drive.time;p=control['phase'];fixed=constraints(m,mc,p);elapsed=now-control['phase_start'];next_time=min(duration,now+outer_step,next_decision)
            for name,length in (('settle',mc['settle_s']),('lift',mc['lift_duration_s']),('stop',mc['settle_s']),('brake_transfer',mc['brake_rise_s']),('unload',mc['unload_s']),('hold',mc['hold_s'])):
                if p==name and elapsed<length-1e-11:next_time=min(next_time,control['phase_start']+length)
            brake=mc['brake_capacity_Nm'] if p in ('unload','hold') else 0.
            if p=='brake_transfer':
                tick=mc['brake_sample_s'];index=int(np.floor((elapsed+1e-11)/tick));brake=mc['brake_capacity_Nm']*smooth(index*tick/mc['brake_rise_s'])
                next_time=min(next_time,control['phase_start']+(index+1)*tick)
            dt=float(next_time-now);clutch=0. if control['isolated'] else mc['clutch_capacity_Nm']
            roots=(('receiver_overload',lambda z:c['receiver']['retention_N']-launch.loads(m,env.launch_environment,z)['receiver_force_N'],-1),)
            for attempt in range(16):
                try:
                    candidate,row=stiff.advance(m,env,s,dt,fixed=fixed,clutch_capacity=clutch,brake_capacity=brake,isolated=control['isolated'],command=controller,
                        tolerance=tolerance,maximum_step=min(maximum_step,dt),state_events=roots,diagnostics=lambda z:motion_diagnostics(m,env,z))
                    break
                except (RuntimeError,ValueError) as rejected:
                    message=str(rejected)
                    if not (message.startswith('Ledger quadrature refinement budget') or message in ('Independent heat quadrature disagrees with stiff solver','RK stage outside bus voltage domain')) or dt/2<1e-8:raise
                    rejections.append(dict(time=now,duration_s=dt,reason=message));dt/=2
            else:raise RuntimeError('Rejected interval budget exhausted without advancing state')
            s=candidate;intervals.append(row);event=row['event']
            metrics=control['verification'];metrics['peak_current_A']=max(metrics['peak_current_A'],row['accepted_midpoint_peak_current_A'])
            if p=='stop':
                control['quiet_stop_s']=control['quiet_stop_s']+row['duration_s'] if row['accepted_midpoint_diagnostic_peaks']['handover_speed_m_s']<=mc['stop_speed_m_s'] else 0.
            if p=='hold':metrics['peak_hold_speed_m_s']=max(metrics['peak_hold_speed_m_s'],row['accepted_midpoint_peak_person_speed_m_s'])
            if event:
                control['events'].append(dict(time=s.drive.time,kind=event))
                if event=='receiver_overload':launch.fail_capture(env.launch_environment,s.drive,memory,event);raise RuntimeError('Receiver physical overload')
                if event.startswith('bms_'):s=replace(s,drive=replace(s.drive,bms_open=True));raise RuntimeError('Electrical protection trip; nominal mission rejected')
                if event.endswith('zero_slip'):
                    index=0 if event.startswith('clutch') else 1;s=a.h.project(m,s,(index,),fixed)
                epsilon=min(1e-5,duration-s.drive.time)
                if epsilon>1e-12:s=a.h.step(m,s,epsilon,environment=env,fixed=fixed,request=controller(s.drive),clutch_capacity=clutch,brake_capacity=brake,isolated=control['isolated'])
            frames.append(frame());metrics['maximum_energy_error_J']=max(metrics['maximum_energy_error_J'],abs(frames[-1]['energy_error_J']))
            if int(s.drive.time)!=last:
                last=int(s.drive.time);print(dict(time=s.drive.time,phase=p,travel=frames[-1]['person_travel_m'],length=s.drive.q[6],current=s.drive.circuit[0],energy=frames[-1]['energy_error_J'],wall_s=time.perf_counter()-began),flush=True)
        if control['phase']!='hold' or s.drive.time-control['phase_start']<mc['hold_s']-1e-9:raise RuntimeError('Full mission horizon exhausted before completed hold')
    except Exception as exc:error=repr(exc);print(dict(error=error,time=s.drive.time),flush=True)
    checkpoint('final-restart' if error is None else 'failure-restart')
    final=frame();scale=max(c['launch']['work_J'],(m.mechanical.person_mass+m.mechanical.dry_mass)*(-m.mechanical.gravity[1])*mc['lift_m'],sum(s.drive.circuit[3:])+s.drive.environment_heat+s.drive.brake_heat+s.drive.clutch_heat)
    metrics=control['verification'];checks=dict(completed=error is None,sources_unchanged=sources()==manifest,join_state_unchanged=True,
        current=metrics['peak_current_A']<=100.,energy=metrics['maximum_energy_error_J']<=1e-6+1e-5*scale,
        travel=abs(final['person_travel_m']-mc['lift_m'])<=.01,hold_speed=metrics['peak_hold_speed_m_s']<=.005,
        isolated=control['isolated'],hold_duration=control['phase']=='hold' and s.drive.time-control['phase_start']>=10.,no_electrical_trip=not s.drive.bms_open)
    result=dict(passed=all(checks.values()),checks=checks,error=error,final_time_s=s.drive.time,elapsed_s=time.perf_counter()-began,
        final_person_travel_m=final['person_travel_m'],controller=control,prehistory=prehistory,source_manifest=manifest,energy_gate_J=1e-6+1e-5*scale,
        numerical_rejections=rejections,checkpoints=checkpoints,scope=mc['scope'],numerics=numerics)
    for name,obj in (('summary',result),('config',dict(launch=c,mission=mc)),('frames',frames),('intervals',intervals)):
        (output/(name+'.json')).write_text(artifact_json.dumps(obj),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('controller','source_manifest','numerical_rejections')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--from-launch',type=Path);p.add_argument('--case',choices=('hit','miss'),default='hit')
    p.add_argument('--duration',type=float,default=40.);p.add_argument('--tolerance',type=float,default=1e-7);p.add_argument('--maximum-step',type=float,default=.002);p.add_argument('--config',type=Path);p.add_argument('--resume',type=Path);args=p.parse_args()
    result=run(args.output,from_launch=args.from_launch,case=args.case,duration=args.duration,tolerance=args.tolerance,maximum_step=args.maximum_step,
        config=None if args.config is None else json.loads(args.config.read_text(encoding='utf-8')),resume=args.resume)
    raise SystemExit(0 if result['passed'] else 1)
