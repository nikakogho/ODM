"""Continuous supported service bench; exact-state reference control, not N12."""
import argparse,json,time,hashlib
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
from experiments import variational_electrical as d,variational_hybrid as h
from scripts import run_n10_supported_pneumatic as base,n10_capacity_events as events,n05_stiff_interval as stiff,variational_restart as restart
from scripts import n10_dump as dump,n10_inverter as inverter,n10_pneumatic as pneu,n10_worn_brake as worn,disc_caliper_screen as catalogue
from scripts import n10_service_control as control
from scripts import n10_service_guards as guards,n10_service_policy as policy

SCENARIOS=('nominal','no_release','slow_release','blocked_exhaust')


def complete_grid(samples,grid):
    actual=np.asarray([r['time_s'] for r in samples],dtype=float);expected=np.asarray(grid,dtype=float)
    return bool(actual.size>0 and actual.shape==expected.shape and np.all(np.isfinite(actual)) and np.all(np.isfinite(expected)) and np.max(abs(actual-expected))<1e-12)


def smooth(u):
    u=max(0.,min(1.,u));return 10*u**3-15*u**4+6*u**5


def target(t,length,travel):
    u=max(0.,min(1.,t-.4));return (length+travel*smooth(u),travel*(30*u*u-60*u**3+30*u**4),travel*(60*u-180*u*u+120*u**3))


def demand(s,*,length,travel,mass):
    feed=-mass*9.81
    if s.time>=2.3:return 0.
    if s.time<.2:return feed*smooth(s.time/.15)
    if s.time>=2.:return feed*(1-smooth((s.time-2.)/.3))
    position,velocity,acceleration=target(s.time,length,travel)
    return feed+mass*acceleration-4000*(s.q[6]-position)-1000*(s.v[6]-velocity)


def sources():
    paths=[Path(__file__),Path(base.__file__),Path(stiff.__file__),Path(events.__file__),Path(worn.__file__),Path(catalogue.__file__),Path(control.__file__),Path(guards.__file__),Path(policy.__file__),Path('simulation/configs/pfs47-catalogue-screen.json')]
    return {**restart.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def fixture(scenario='nominal'):
    if scenario not in SCENARIOS:raise ValueError('Declared service scenario required')
    m,env,state,fixed=base.fixture(valves=True)
    spec,_=catalogue.parse(Path('simulation/configs/pfs47-catalogue-screen.json').read_bytes())
    brake,wear=worn.reference(spec,pneu.Parameters(flow_viscosity_Pa_s=1.85e-5),wear_m=0.,friction_coefficient=.35,braking_radius_m=.079502,count=2)
    if scenario=='no_release':brake=replace(brake,plant=replace(brake.plant,supply_area=0.))
    if scenario=='slow_release':m=replace(m,valves=replace(m.valves,release_time_constant_s=.5))
    # Match the existing N04 provisional service gearbox/current envelope;
    # the pneumatic-only bench's 16:1/100 Nm/rad/60 A toy values are not used
    # as a selected-part qualification. Actual rotor inertias remain owned.
    electrical=replace(m.electrical,gear=replace(m.electrical.gear,ratio=25.,mesh_stiffness=10000.),transfer=replace(m.electrical.transfer,dt=1e-5),current_limit=100.)
    m=replace(m,electrical=electrical,pneumatic=brake,dump=dump.Parameters(thermal_hysteresis_K=10.),inverter=inverter.Parameters())
    s=replace(d.initial(m,stretch=1+(m.mechanical.hook_mass+m.mechanical.density/2)*9.81/m.mechanical.ea),isolated=False)
    chosen=h.select(m,s,(120.,None),known_zero=(0,1),environment=env,fixed=fixed)
    if chosen!=(0,0):raise ValueError('Supported initial hold unavailable')
    return m,env,h.State(replace(s,mode='both'),chosen),fixed,wear


def observe(m,state,command):
    if m.caliper_bank is not None:
        s=state.drive;p=m.caliper_bank
        _,meta=d.bank_law.evaluate(p,s.bank_state,s.bank_controls,s.circuit[1],d.bank_gravity(m,s.q),s.bank_regulator_fault,s.bank_relief_fault)
        return dict(time_s=s.time,paid_length_m=s.q[6],payload_down_m=s.q[7],payload_speed_m_s=s.v[7],paid_speed_m_s=s.v[6],
            current_A=s.circuit[0],bus_V=s.circuit[1],ocv_V=s.circuit[2],circuit_heat_J=s.circuit[3:],brake_heat_J=s.brake_heat,
            clutch_heat_J=s.clutch_heat,drive_loss_heat_J=s.drive_loss_heat,thermal_energy_J=s.thermal_energy,thermal_export_J=s.thermal_export,
            capacity_Nm=d.capacity_limits(m,s.thermal_energy,(120.,None),bank=s.bank_state)[1],request_N=command(s),modes=state.modes,
            isolated=s.isolated,bank=meta,bank_state=s.bank_state,bank_controls=[asdict(c) for c in s.bank_controls],bank_regulator_fault=s.bank_regulator_fault,bank_relief_fault=s.bank_relief_fault,
            dump=asdict(s.dump_state),inverter=asdict(s.inverter_state),pilot_heat_J=sum(s.bank_state[p.air_size+3*i+2] for i in range(p.supply.count)))
    s=state.drive;valve=d.valve_law.evaluate(m.valves,s.valve_state,s.pneumatic_control,s.circuit[1])[1]
    gas=pneu.evaluate(d.pneumatic_plant(m,s.q),s.pneumatic_state,s.pneumatic_control,flow_fractions=valve['flow_fractions'])[1]
    return dict(time_s=s.time,paid_length_m=s.q[6],payload_down_m=s.q[7],payload_speed_m_s=s.v[7],paid_speed_m_s=s.v[6],
        current_A=s.circuit[0],bus_V=s.circuit[1],ocv_V=s.circuit[2],circuit_heat_J=s.circuit[3:],brake_heat_J=s.brake_heat,
        clutch_heat_J=s.clutch_heat,drive_loss_heat_J=s.drive_loss_heat,thermal_energy_J=s.thermal_energy,thermal_export_J=s.thermal_export,
        capacity_Nm=d.capacity_limits(m,s.thermal_energy,(120.,None),s.pneumatic_state)[1],request_N=command(s),modes=state.modes,
        isolated=s.isolated,gas=gas,dump=asdict(s.dump_state),inverter=asdict(s.inverter_state),
        pilot_heat_J=s.valve_state[2],valve_fractions=s.valve_state[:2],pneumatic_state=s.pneumatic_state)


def run(output,*,travel=-.1,tolerance=1e-7,duration=3.,budget=1200.,scenario='nominal'):
    if output.exists():raise ValueError('Fresh output required')
    if travel not in (-.1,.1) or not 0<duration<=3. or tolerance not in (1e-7,1e-8) or scenario not in SCENARIOS:raise ValueError('Declared service bench settings required')
    output.mkdir(parents=True);manifest=sources();began=time.perf_counter()
    m,env,state,fixed,wear=fixture(scenario=scenario);initial=state;energy=h.accounted(m,state);length=state.drive.q[6]
    motion_authorized=False;unload_authorized=False;release_check=None;holding_check=None;isolation_checks=[]
    def command(s):
        return policy.force(s,length=length,travel=travel,mass=m.mechanical.hook_mass+m.mechanical.density/2,motion_authorized=motion_authorized,unload_authorized=unload_authorized)
    frames=[];samples=[];intervals=[];joins=[];checkpoints=[];failure=None;preload=None;stop_check=None;isolated=False;isolation_length=None;phase_checkpoints=set()
    grid=np.arange(round(duration/.01)+1)*.01
    def record(kind,sample=None,destination=None):
        observed=state if sample is None else sample
        entry=dict(kind=kind,energy_error_J=h.accounted(m,observed)-energy,**observe(m,observed,command))
        (frames if destination is None else destination).append(entry)
        with (output/'observations.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(dict(channel='frames' if destination is None else 'samples',observation=entry),allow_nan=False)+'\n')
    def checkpoint(name):
        s=state.drive;commands=[dict(time=0.,request=command(s),clutch_capacity=0. if isolated else 120.,brake_capacity=None,isolated=isolated,pneumatic_control=asdict(s.pneumatic_control),dump_fault=s.dump_state.fault,inverter_powered=s.inverter_state.powered)]
        payload=dict(runtime=restart.pack(m,env,state,commands,dt=1e-6,energy_reference=energy),length=length,travel=travel,preload=preload,stop_check=stop_check,isolated=isolated,isolation_length=isolation_length,fixed=fixed,tolerance=tolerance,source_manifest=manifest,
            scenario=scenario,motion_authorized=motion_authorized,unload_authorized=unload_authorized,release_check=release_check,holding_check=holding_check)
        path=output/(name+'.json');path.write_text(restart.canonical(payload),encoding='utf-8');checkpoints.append(path.name)
    record('initial');record('sample',state,samples);last_progress=-1
    try:
        while state.drive.time<duration-1e-12:
            if time.perf_counter()-began>budget:raise RuntimeError(f'Service bench {budget:g}-second review budget')
            now=state.drive.time
            if now>=.2-1e-12 and preload is None:
                y,rhs,_=d.interval(m,state.drive,request=command(state.drive),clutch_capacity=120.,brake_capacity=None,fixed=fixed,environment=env)
                rhs(y);preload=float(rhs.last_reactions.get('brake',float('inf')))
                checkpoint('preload')
                if abs(preload)>=5.:raise RuntimeError('Preload did not unload brake')
            if now>=.4-1e-12 and release_check is None:
                release_check=guards.release_ready(m,state);motion_authorized=release_check['passed'];checkpoint('release-check')
            if now>=1.8-1e-12 and stop_check is None:
                stop_check=dict(position_error_m=state.drive.q[6]-length-(travel if motion_authorized else 0.),paid_speed_m_s=state.drive.v[6],payload_speed_m_s=state.drive.v[7])
                checkpoint('motor-stop')
                if abs(stop_check['position_error_m'])>=.005 or max(abs(stop_check['paid_speed_m_s']),abs(stop_check['payload_speed_m_s']))>=.01:raise RuntimeError('Motor stop did not settle; holding-brake vent inhibited')
            if now>=2.-1e-12 and holding_check is None:
                holding_check=guards.holding_ready(m,env,state,fixed);unload_authorized=holding_check['passed'];checkpoint('holding-check')
            for boundary,name in ((.4,'motion-start'),(1.4,'motion-end'),(2.,'unload-start'),(2.3,'isolation-request')):
                if abs(now-boundary)<1e-12 and name not in phase_checkpoints:checkpoint(name);phase_checkpoints.add(name)
            if now>=2.3-1e-12 and unload_authorized and not isolated:
                isolation_check=guards.isolation_ready(m,env,state,fixed);isolation_checks.append(dict(time_s=now,**isolation_check))
                if isolation_check['passed']:
                    isolated=True;isolation_length=state.drive.q[6];state=replace(state,drive=replace(state.drive,isolated=True));checkpoint('isolation')
            release=.2-1e-12<=now<1.8-1e-12 and (release_check is None or release_check['passed'])
            state=replace(state,drive=replace(state.drive,pneumatic_control=pneu.Control(release=release,exhaust_blocked=scenario=='blocked_exhaust' and now>=1.8-1e-12)))
            caps=(0. if isolated else 120.,None)
            end=min(duration,now+.01,*[x for x in (.2,.4,1.4,1.8,2.,2.3) if x>now+1e-12])
            times=np.clip(grid[(grid>samples[-1]['time_s']+1e-12)&(grid>=now-1e-12)&(grid<=end+1e-12)]-now,0.,end-now)
            state,row=stiff.advance(m,env,state,end-now,fixed=fixed,command=command,clutch_capacity=caps[0],brake_capacity=None,isolated=isolated,tolerance=tolerance,maximum_step=.001,
                sample_times=times,on_sample=lambda sample:record('sample',sample,samples))
            intervals.append(row);record(row['event'] or 'interval')
            if row['event']=='bus_overvoltage':raise RuntimeError('Terminal bus overvoltage')
            if row['event'] and row['event'].startswith(('brake_','clutch_')):
                state,join=events.transition(m,env,state,row['event'],caps=caps,fixed=fixed,request=command(state.drive),isolated=isolated,bracket_s=1e-8 if tolerance==1e-7 else 5e-9)
                joins.append(join);record('after_'+row['event'])
            if len(intervals)>3000:raise RuntimeError('Service event-count review budget')
            if abs(frames[-1]['energy_error_J'])>1e-5:raise RuntimeError('Service global energy gate')
            if int(state.drive.time*5)!=last_progress:
                last_progress=int(state.drive.time*5);print(dict(time=state.drive.time,travel=state.drive.q[6]-length,current=state.drive.circuit[0],payload_speed=state.drive.v[7],event=row['event'],wall_s=time.perf_counter()-began),flush=True)
        checkpoint('final')
    except Exception as error:
        failure=repr(error)
        checkpoint('failure')
    peaks=dict(current_A=max((r['accepted_midpoint_peak_current_A'] for r in intervals),default=0.),energy_J=max(abs(f['energy_error_J']) for f in (*frames,*samples)))
    final=frames[-1]
    checks=dict(completed=failure is None and duration==3.,preload=preload is not None and abs(preload)<5.,isolated=isolated,
        position=abs(final['paid_length_m']-length-travel)<.005,final_payload_speed=abs(final['payload_speed_m_s'])<.01,
        hold_drift=isolated and abs(final['paid_length_m']-isolation_length)<.001,current=peaks['current_A']<=100.,energy=peaks['energy_J']<=1e-5,sources_unchanged=manifest==sources(),
        motor_stop=stop_check is not None and abs(stop_check['position_error_m'])<.005 and max(abs(stop_check['paid_speed_m_s']),abs(stop_check['payload_speed_m_s']))<.01,
        complete_samples=complete_grid(samples,grid),
        release_confirmed=motion_authorized,holding_confirmed=unload_authorized)
    peak_unintended=max(abs(f['paid_length_m']-length) for f in (*frames,*samples))
    if scenario=='nominal':expected_response=all(checks.values());outcome='brake_only_hold' if expected_response else 'incomplete_or_failed_nominal'
    elif scenario in ('no_release','slow_release'):
        expected_response=release_check is not None and not motion_authorized and isolated and peak_unintended<.005 and checks['final_payload_speed']
        outcome='motion_inhibited_then_brake_hold' if expected_response else 'failed_release_interlock'
    else:
        expected_response=motion_authorized and holding_check is not None and not unload_authorized and not isolated and checks['position'] and checks['final_payload_speed'] and abs(final['current_A'])>1.
        outcome='motor_support_retained' if expected_response else 'failed_transfer_interlock'
    verified=expected_response and all(checks[k] for k in ('completed','preload','current','energy','sources_unchanged','motor_stop','complete_samples'))
    report=dict(checks=checks,passed=all(checks.values()),verified=verified,expected_response=expected_response,outcome=outcome,scenario=scenario,failure=failure,duration_s=state.drive.time,elapsed_s=time.perf_counter()-began,travel_m=travel,tolerance=tolerance,
        peaks=peaks,source_manifest=manifest,model=asdict(m),initial=asdict(initial),final=asdict(state),wear=wear,preload_Nm=preload,stop_check=stop_check,frames=frames,samples=samples,intervals=intervals,joins=joins,checkpoints=checkpoints,
        release_check=release_check,holding_check=holding_check,isolation_checks=isolation_checks,peak_material_deviation_m=peak_unintended,
        scope='Fixed-housing 120 kg point-payload one-cell service bench; exact-state reference controller and provisional actuation. Fault verification is not nominal mission success. Not free wearer, distributed guide/slack or physical qualification.')
    (output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print({k:report[k] for k in ('checks','passed','verified','outcome','failure','duration_s','elapsed_s','peaks')},flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--travel',type=float,choices=(-.1,.1),default=-.1);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);p.add_argument('--duration',type=float,default=3.);p.add_argument('--scenario',choices=SCENARIOS,default='nominal');args=p.parse_args()
    report=run(args.output,travel=args.travel,tolerance=args.tolerance,duration=args.duration,scenario=args.scenario)
    raise SystemExit(0 if report['verified'] else 1)
