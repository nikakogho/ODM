"""Same-store launch/payout/finite-receiver diagnostic; conditional actuation.

The 500 J spring is an equivalent finite-stroke force profile, not a selected
launcher or a claim that a 1.5 kg catalogue product supplies this work.
"""
import argparse,hashlib,json,time,copy
from dataclasses import asdict,replace,dataclass
from pathlib import Path
import numpy as np
from scripts import n04_model as a,n05_stiff_interval as stiff,artifact_json
from scripts.variational_dissipation import Parameters


def reference():
    c=a.reference();c['cable'].update(initial_length_m=.21,initial_stretch=1.,ea_N=250000.)
    c['gravity_m_s2']=[0.,-9.81,0.];c['outlet_assembly_m']=[-.32,-.36,.04]
    return dict(schema='n06-launch-v1',input=c,launch=dict(work_J=500.,stroke_m=.40,rear_assembly_m=[-.32,-.30,.04],
        initial_gap_m=.15,trigger_time_s=.05,profile='equivalent conservative compression spring; unselected actuator'),
        receiver=dict(center_m=[-.32,8.10,.04],normal=[0.,1.,0.],aperture_m=.05,depth_m=.30,
            stiffness_N_m=10000.,damping_N_s_m=80.,keeper_delay_s=.008,retention_N=5000.),
        air=dict(density_kg_m3=1.225,hook_cd_area_m2=.003),payout=dict(drag_N=2.,stop_buffer_m=.25,stop_stiffness_N_m=100000.,stop_damping_N_s_m=100.,
            capture_brake_delay_s=.02,capture_brake_rise_s=.05,brake_sample_s=.005,brake_capacity_Nm=145.),
        support='Fixed carrier/person launch bench; projectile free in 3D. Recoil checked separately, no free-suspension claim')


def initial(config,backend='compiled'):
    if set(config)!=set(reference()) or config['schema']!='n06-launch-v1':raise ValueError('Exact N06 input contract')
    for group in ('launch','receiver','air','payout'):
        if set(config[group])!=set(reference()[group]):raise ValueError('Exact N06 nested input contract')
    l=config['launch'];r=config['receiver'];p=config['payout']
    for value in (l['work_J'],l['stroke_m'],l['initial_gap_m'],l['trigger_time_s'],r['aperture_m'],r['depth_m'],r['stiffness_N_m'],r['retention_N'],p['stop_buffer_m'],p['stop_stiffness_N_m']):a.mp.positive_mass(value)
    for value in (r['keeper_delay_s'],r['damping_N_s_m'],p['drag_N'],p['stop_damping_N_s_m'],p['capture_brake_delay_s'],p['brake_capacity_Nm'],config['air']['density_kg_m3'],config['air']['hook_cd_area_m2']):a.d.finite(value,'passive input',nonnegative=True)
    a.mp.positive_mass(p['capture_brake_rise_s'])
    a.mp.positive_mass(p['brake_sample_s'])
    normal=np.asarray(r['normal'],float)
    if normal.shape!=(3,) or abs(np.linalg.norm(normal)-1)>1e-12:raise ValueError('Unit receiver normal')
    m,env,s,info=a.build(config['input'],backend);mm=m.mechanical
    if not p['stop_buffer_m']<mm.total_length-s.drive.q[6]:raise ValueError('End-stop buffer must fit within inventory')
    q=np.array(s.drive.q);hook=np.asarray(l['rear_assembly_m'])+np.array([0.,l['initial_gap_m'],0.])
    outlet=np.asarray(config['input']['outlet_assembly_m'])
    if np.linalg.norm(hook-outlet)>q[6]*(1+1e-10):raise ValueError('Loaded projectile must match initial material without hidden preload')
    for i in range(mm.cells):q[7+3*i:10+3*i]=outlet+(i+1)/mm.cells*(hook-outlet)
    s=replace(s,drive=replace(s.drive,q=tuple(map(float,q)),isolated=True))
    # A real external bench carries launch reactions; release for N07 is explicit.
    fixed=tuple(range(6))+tuple(range(mm.size-8,mm.size-2))
    rotation=np.asarray(info['carrier_principal_to_assembly']);origin=np.asarray(info['carrier_origin_assembly_m'])
    rear=tuple(rotation.T@(np.asarray(l['rear_assembly_m'])-origin))
    launch=a.e.Spring(a.e.Point('upper',rear),a.e.Point('hook'),l['initial_gap_m']+l['stroke_m'],2*l['work_J']/l['stroke_m']**2,0.,'compression')
    env=replace(env,springs=(*env.springs,launch),dissipation=Parameters(air_density=config['air']['density_kg_m3'],hook_cd_area=config['air']['hook_cd_area_m2']))
    info.update(launch_profile_work_J=l['work_J'],launch_initial_force_N=2*l['work_J']/l['stroke_m'],
        scope=config['support'],launcher_hardware_qualified=False)
    return m,env,s,fixed,info


def hook(m,s):
    i=7+3*(m.mechanical.cells-1);return np.array(s.q[i:i+3]),np.array(s.v[i:i+3])


@dataclass(frozen=True)
class Environment:
    base: object
    config: dict
    memory: dict

    @property
    def mechanical(self):return self.base.mechanical

    def extra(self,q,v):
        mm=self.mechanical;c=self.config;r=c['receiver'];p=c['payout'];f=np.zeros(mm.size);heat=0.;u=0.
        # Smooth passive guide/bearing drag, conjugate to paid material length.
        drag=p['drag_N']*np.tanh(v[6]/.02);f[6]-=drag;heat+=drag*v[6]
        compression=q[6]-(mm.total_length-p['stop_buffer_m'])
        if compression>0:
            elastic=p['stop_stiffness_N_m']*compression;load=max(0.,elastic+p['stop_damping_N_s_m']*v[6])
            f[6]-=load;heat+=(load-elastic)*v[6];u+=.5*p['stop_stiffness_N_m']*compression**2
        i=7+3*(mm.cells-1);x=q[i:i+3];vel=v[i:i+3];normal=np.array(r['normal']);center=np.array(r['center_m'])
        penetration=float((x-center)@normal)
        if self.memory['phase'] in ('entering','retained') and penetration>0:
            elastic=r['stiffness_N_m']*penetration;speed=float(vel@normal);load=max(0.,elastic+r['damping_N_s_m']*speed)
            f[i:i+3]-=load*normal;heat+=(load-elastic)*speed;u+=.5*r['stiffness_N_m']*penetration**2
        if self.memory['phase']=='retained':
            delta=x-np.array(self.memory['anchor']);f[i:i+3]-=r['stiffness_N_m']*delta+r['damping_N_s_m']*vel
            u+=.5*r['stiffness_N_m']*float(delta@delta);heat+=r['damping_N_s_m']*float(vel@vel)
        return f,float(heat),float(u)

    def __call__(self,q,v):
        base=replace(self.base,springs=self.base.springs[:-1]) if self.memory.get('launch_exited',False) else self.base
        f,h=base(q,v);extra,heat,_=self.extra(np.asarray(q),np.asarray(v));return f+extra,h+heat

    def potential(self,q):
        base=replace(self.base,springs=self.base.springs[:-1]) if self.memory.get('launch_exited',False) else self.base
        return base.potential(q)+self.extra(np.asarray(q),np.zeros(self.mechanical.size))[2]


def sources():
    names=('scripts/n06_launch.py','scripts/n05_stiff_interval.py','scripts/physical_increment_jacobian.py','scripts/passive_rate_quadrature.py')
    return {**a.source_manifest(),**{n:hashlib.sha256((a.restart.ROOT/n).read_bytes()).hexdigest() for n in names}}


def loads(m,env,state):
    q=np.asarray(state.q);mm=m.mechanical;_,_,_,points,_=a.w.kinematics(mm,q)
    tension=np.maximum(0.,np.linalg.norm(np.diff(points,axis=0),axis=1)/(q[6]/mm.cells)-1)*mm.ea
    x,v=hook(m,state);r=env.config['receiver'];normal=np.asarray(r['normal']);force=np.zeros(3)
    if env.memory['phase'] in ('entering','retained'):
        penetration=float((x-r['center_m'])@normal)
        if penetration>0:force-=normal*max(0.,r['stiffness_N_m']*penetration+r['damping_N_s_m']*float(v@normal))
    if env.memory['phase']=='retained':force-=r['stiffness_N_m']*(x-env.memory['anchor'])+r['damping_N_s_m']*v
    return dict(endpoint_tension_N=float(tension[-1]),receiver_force_N=float(np.linalg.norm(force)),hook_speed_m_s=float(np.linalg.norm(v)),
        paid_length_m=float(q[6]),stop_compression_m=max(0.,q[6]-mm.total_length+env.config['payout']['stop_buffer_m']))


def brake_command(config,memory,now,case):
    """Declared zero-order-held actuator command, independent of solver retries."""
    p=config['payout'];brake=p['brake_capacity_Nm'] if case=='interrupted' and now>=.09-1e-11 else 0.;boundary=None
    if memory['retained_time'] is not None:
        start=memory['retained_time']+p['capture_brake_delay_s'];tick=p['brake_sample_s']
        index=int(np.floor((now-start+1e-11)/tick))
        u=max(0.,min(1.,index*tick/p['capture_brake_rise_s']))
        brake=max(brake,p['brake_capacity_Nm']*(10*u**3-15*u**4+6*u**5))
        if now<start-1e-11:boundary=start
        elif u<1.:boundary=start+(index+1)*tick
    return float(brake),boundary


def fail_capture(env,state,memory,kind):
    before=env.potential(state.q);memory['phase']='failed_capture';released=before-env.potential(state.q)
    if released<-1e-9:raise RuntimeError('Capture transition created unowned potential energy')
    memory['released_energy_J']+=released
    memory['events'].append(dict(time=state.time,kind=kind,released_energy_J=released))


def pack(c,m,base_env,s,mem,case,numerics,energy):
    schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=True)]
    payload=dict(schema='n06-owned-state-v2',config=c,sources=sources(),memory=mem,case=case,numerics=numerics,
        actuation_owner='n06 launch/capture lifecycle, not inner placeholder schedule',
        runtime=a.restart.pack(m,base_env,s,schedule,dt=m.electrical.transfer.dt,energy_reference=energy))
    return dict(payload=payload,sha256=a.restart.digest(payload))


def unpack(path):
    obj=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=a.restart.unique)
    if set(obj)!={'payload','sha256'} or a.restart.digest(obj['payload'])!=obj['sha256']:raise ValueError('N06 restart integrity')
    p=obj['payload']
    if set(p)!={'schema','config','sources','memory','case','numerics','actuation_owner','runtime'} or p['schema']!='n06-owned-state-v2' or p['sources']!=sources():raise ValueError('N06 restart source/schema contract')
    m,base_env,s,_,_,energy=a.restart.unpack(a.restart.canonical(p['runtime']));check,env,_,fixed,info=initial(p['config'],m.numerical_backend)
    if check!=m or base_env!=env:raise ValueError('N06 model/config mismatch')
    mem=p['memory']
    if mem['phase'] not in ('loaded','flight','entering','retained','miss','failed_capture'):raise ValueError('Known capture phase')
    for key in ('triggered','launch_exited'):
        if type(mem[key]) is not bool:raise ValueError('Explicit trigger state')
    if mem['launch_exited'] and not mem['triggered']:raise ValueError('Impossible launcher exit')
    if mem['phase']=='retained' and (mem['anchor'] is None or mem['retained_time'] is None or not mem['triggered']):raise ValueError('Complete retention history')
    for key in ('entry_time','retained_time'):
        if mem[key] is not None and not 0<=mem[key]<=s.drive.time:raise ValueError('Event clock boundary')
    return p['config'],m,base_env,s,fixed,info,mem,p['case'],p['numerics'],energy


def run(output,*,case='hit',config=None,duration=2.,tolerance=1e-7,maximum_step=.002,outer_step=.02,budget=600.,resume=None):
    if output.exists():raise ValueError('Fresh output required')
    if case not in ('hit','miss','partial','weak_receiver','command_loss','interrupted','end_of_line'):raise ValueError('Known launch case')
    if not 0<duration<=10 or not 0<outer_step<=.05:raise ValueError('Bounded launch horizon')
    c=copy.deepcopy(reference() if config is None else config)
    if case=='miss' and resume is None:c['receiver']['center_m'][0]+=.20
    if case=='partial' and resume is None:c['receiver']['keeper_delay_s']=.25
    if case=='weak_receiver' and resume is None:c['receiver']['retention_N']=50.
    if case=='end_of_line' and resume is None:
        c['input']['cable']['total_length_m']=2.
        row=next(x for x in c['input']['package']['components'] if x['name']=='left_rope');row['mass_kg']=.03
    output.mkdir(parents=True);began=time.perf_counter();manifest=sources()
    if resume:
        c,m,base_env,s,fixed,info,mem,case,numerics,base=unpack(resume)
        tolerance=numerics['tolerance'];maximum_step=numerics['maximum_step'];outer_step=numerics['outer_step']
        env=Environment(base_env,c,mem)
    else:
        m,base_env,s,fixed,info=initial(c)
        mem=dict(phase='loaded',triggered=False,launch_exited=False,entry_time=None,retained_time=None,anchor=None,events=[],released_energy_J=0.,peaks={},maximum_energy_error_J=0.)
        env=Environment(base_env,c,mem);base=a.energy(m,env,s)
        numerics=dict(tolerance=tolerance,maximum_step=maximum_step,outer_step=outer_step)
    if duration<=s.drive.time:raise ValueError('Future continuation time')
    frames=[];intervals=[];rejections=[];checkpoints=[];error=None
    def frame():
        x,v=hook(m,s.drive)
        return dict(time=s.drive.time,q=s.drive.q,v=s.drive.v,circuit=s.drive.circuit,phase=mem['phase'],hook_position_m=x.tolist(),hook_velocity_m_s=v.tolist(),
            material_length_m=s.drive.q[6],material_rate_m_s=s.drive.v[6],energy_error_J=a.energy(m,env,s)+mem['released_energy_J']-base,
            environment_heat_J=s.drive.environment_heat,brake_heat_J=s.drive.brake_heat,clutch_heat_J=s.drive.clutch_heat,loads=loads(m,env,s.drive))
    frames.append(frame());last=-1
    def record(kind,**kwargs):mem['events'].append(dict(time=s.drive.time,kind=kind,**kwargs))
    def checkpoint(name):
        (output/(name+'.json')).write_text(a.restart.canonical(pack(c,m,base_env,s,mem,case,numerics,base)),encoding='utf-8');checkpoints.append(name+'.json')
    try:
        while s.drive.time<duration-1e-11:
            if time.perf_counter()-began>budget:raise RuntimeError('N06 10 minute exploratory review budget reached')
            now=s.drive.time;r=c['receiver'];normal=np.asarray(r['normal']);center=np.asarray(r['center_m'])
            if now>=c['launch']['trigger_time_s']-1e-11 and not mem['triggered'] and case!='command_loss':
                mem['triggered']=True;mem['phase']='flight';record('trigger')
            if mem['phase']=='entering' and now>=mem['entry_time']+r['keeper_delay_s']-1e-11:
                mem['phase']='retained';mem['anchor']=hook(m,s.drive)[0].tolist();mem['retained_time']=now;record('keeper_retained');checkpoint('keeper-boundary')
            # Engagement can create an immediately over-capacity damping load.
            # A crossing-only root would miss a value already beyond its limit.
            if mem['phase']=='retained' and loads(m,env,s.drive)['receiver_force_N']>r['retention_N']:
                fail_capture(env,s.drive,mem,'retention_failure')
            active_fixed=fixed if mem['triggered'] else (*fixed,*range(7,7+3*m.mechanical.cells))
            roots=[]
            if mem['triggered'] and not mem['launch_exited']:
                spring=base_env.springs[-1]
                roots.append(('launch_exit',lambda z:float(np.linalg.norm(hook(m,z)[0]-a.e.point(m.mechanical,np.asarray(z.q),spring.a)[0])-spring.rest),1))
            if mem['phase']=='flight':roots.append(('receiver_plane',lambda z:float((hook(m,z)[0]-center)@normal),1))
            if mem['phase']=='entering':
                # At entry, absolute positions may round to the plane for an
                # initial solver step. Forward velocity is not a rebound.
                def rebound(z):
                    x,v=hook(m,z);distance=float((x-center)@normal)
                    return max(distance,1e-12) if float(v@normal)>0 else distance
                roots.extend([('rebound',rebound,-1),
                    ('receiver_bottom',lambda z:float(r['depth_m']-(hook(m,z)[0]-center)@normal),-1)])
            if mem['phase']=='retained':
                roots.append(('retention_failure',lambda z:r['retention_N']-loads(m,env,z)['receiver_force_N'],-1))
            roots.append(('inventory_exhausted',lambda z:m.mechanical.total_length-1e-5-z.q[6],-1))
            boundaries=[duration,now+outer_step]
            boundaries.extend(x for x in (c['launch']['trigger_time_s'],.09 if case=='interrupted' else duration) if x>now+1e-11)
            if mem['phase']=='entering':boundaries.append(mem['entry_time']+r['keeper_delay_s'])
            brake,brake_boundary=brake_command(c,mem,now,case)
            if brake_boundary is not None:boundaries.append(brake_boundary)
            dt=float(min(boundaries)-now)
            for attempt in range(16):
                try:
                    candidate,row=stiff.advance(m,env,s,dt,fixed=active_fixed,clutch_capacity=0.,brake_capacity=brake,isolated=True,
                        tolerance=tolerance,maximum_step=min(maximum_step,dt),state_events=tuple(roots),diagnostics=lambda z:loads(m,env,z))
                    break
                except RuntimeError as rejected:
                    message=str(rejected)
                    if not (message.startswith('Ledger quadrature refinement budget') or message=='Independent heat quadrature disagrees with stiff solver') or dt/2<1e-8:raise
                    rejections.append(dict(time=now,duration_s=dt,reason=message));dt/=2
            else:raise RuntimeError('Launch temporal rejection budget exhausted without advancing state')
            s=candidate;intervals.append(row);event=row['event']
            for key,value in row['accepted_midpoint_diagnostic_peaks'].items():mem['peaks'][key]=max(mem['peaks'].get(key,0.),value)
            if event=='launch_exit':mem['launch_exited']=True;record(event)
            elif event=='receiver_plane':
                x,v=hook(m,s.drive);delta=x-center;radial=float(np.linalg.norm(delta-normal*(delta@normal)))
                if radial<=r['aperture_m']:mem['phase']='entering';mem['entry_time']=s.drive.time;record('receiver_entry',radial_m=radial)
                else:mem['phase']='miss';record('receiver_miss',radial_m=radial)
            elif event in ('rebound','retention_failure','receiver_bottom'):
                fail_capture(env,s.drive,mem,event)
            elif event=='inventory_exhausted':record(event);frames.append(frame());break
            elif event:
                record(event)
                if event.endswith('zero_slip'):
                    index=0 if event.startswith('clutch') else 1;s=a.h.project(m,s,(index,),active_fixed)
                epsilon=min(1e-5,duration-s.drive.time)
                if epsilon>1e-12:s=a.h.step(m,s,epsilon,environment=env,fixed=active_fixed,clutch_capacity=0.,brake_capacity=brake,isolated=True)
            frames.append(frame())
            mem['maximum_energy_error_J']=max(mem['maximum_energy_error_J'],abs(frames[-1]['energy_error_J']))
            if event in ('launch_exit','receiver_plane'):checkpoint(event+'-boundary')
            if int(s.drive.time*5)!=last:
                last=int(s.drive.time*5);print(dict(time=s.drive.time,phase=mem['phase'],height=frames[-1]['hook_position_m'][1],length=s.drive.q[6],energy=frames[-1]['energy_error_J'],wall_s=time.perf_counter()-began),flush=True)
        a.d.validate(m,s.drive)
    except Exception as exc:error=repr(exc);print(dict(error=error,time=s.drive.time),flush=True)
    checkpoint('final-restart' if error is None else 'failure-restart')
    maxenergy=max(mem['maximum_energy_error_J'],max(abs(f['energy_error_J']) for f in frames));gate=1e-6+1e-5*c['launch']['work_J']
    checks=dict(numerical_completion=error is None and abs(s.drive.time-duration)<1e-9,energy=maxenergy<=gate,sources_unchanged=sources()==manifest,
        inventory=all(0<f['material_length_m']<m.mechanical.total_length for f in frames))
    expected=mem['phase']=='retained' if case=='hit' else mem['phase']=='miss' if case=='miss' else mem['phase']=='failed_capture' if case in ('partial','weak_receiver') else not mem['triggered'] if case=='command_loss' else mem['peaks'].get('stop_compression_m',0.)>0 if case=='end_of_line' else s.drive.brake_heat>0 and mem['phase']!='retained'
    report=dict(case=case,numerical_pass=all(checks.values()),expected_outcome=expected,checks=checks,error=error,final_time_s=s.drive.time,final_phase=mem['phase'],
        maximum_energy_error_J=maxenergy,energy_gate_J=gate,elapsed_s=time.perf_counter()-began,events=mem['events'],numerical_rejections=rejections,source_manifest=manifest,initial=info,
        maximum_hook_height_m=max(f['hook_position_m'][1] for f in frames),peaks=mem['peaks'],checkpoints=checkpoints,numerics=numerics,
        scope='Same-store conditional launcher profile and finite receiver on explicit launch bench; no selected actuator, full cable detail or free suspension qualification')
    for name,obj in (('config',c),('summary',report),('frames',frames),('intervals',intervals)):
        (output/(name+'.json')).write_text(artifact_json.dumps(obj),encoding='utf-8')
    print({k:v for k,v in report.items() if k not in ('source_manifest','initial')},flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',default='hit');p.add_argument('--duration',type=float,default=2.)
    p.add_argument('--tolerance',type=float,default=1e-7);p.add_argument('--maximum-step',type=float,default=.002);p.add_argument('--config',type=Path);p.add_argument('--resume',type=Path);args=p.parse_args()
    result=run(args.output,case=args.case,duration=args.duration,tolerance=args.tolerance,maximum_step=args.maximum_step,
        config=None if args.config is None else json.loads(args.config.read_text(encoding='utf-8')),resume=args.resume)
    raise SystemExit(0 if result['numerical_pass'] and result['expected_outcome'] else 1)
