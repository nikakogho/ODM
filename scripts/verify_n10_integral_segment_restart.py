"""Fresh-process replay of sampled-integral motion through motor-stop checkpoint."""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import asdict
import numpy as np
from scripts import continue_n10_service_cycle as driver,n10_replay_contract as contract


def run(directory,output):
    if output.exists():raise ValueError('Fresh integral replay required')
    output.mkdir(parents=True);began=time.perf_counter();core_manifest=driver.sources()
    paths=[directory/'summary.json',directory/'motion-start.json',directory/'motor-stop.json']
    doc,start,target=[json.loads(p.read_bytes()) for p in paths]
    if not doc['passed'] or doc['controller']!='integral' or not all(doc['checks'].values()):raise ValueError('Passing integral cycle required')
    manifest=doc['source_manifest'];contract.current_manifest(manifest,core_manifest,driver.core.restart.ROOT)
    for cp in (start,target):
        if cp['source_manifest']!=manifest or cp['controller']!='integral' or not cp['motion_authorized'] or cp['unload_authorized'] or cp['isolated']:raise ValueError('Matching powered integral motion checkpoints required')
        if cp['controller_parameters']!=doc['controller_parameters'] or cp['profile']!=doc['profile']:raise ValueError('Matching controller provenance required')
        contract.settings(doc,cp)
    jacobian=contract.settings(doc,start)
    core=driver.core;m,env,state,_,_,energy=core.restart.unpack(core.restart.canonical(start['runtime']))
    _,_,expected,_,_,expected_energy=core.restart.unpack(core.restart.canonical(target['runtime']))
    if energy!=expected_energy or start['physical_energy_reference_J']!=target['physical_energy_reference_J']:raise ValueError('Unbroken energy reference required')
    profile=driver.absolute.Schedule(**start['profile']);p=driver.pi.Parameters(**start['controller_parameters']);memory=driver.pi.Memory(**start['controller_memory']);index=start['controller_sample_index']
    length=start['length'];travel=start['travel_m'];fixed=tuple(start['fixed']);mass=m.mechanical.hook_mass+m.mechanical.density/2
    if start['controller_acceleration_mass_kg']!=doc['controller_acceleration_mass_kg'] or target['controller_acceleration_mass_kg']!=doc['controller_acceleration_mass_kg']:raise ValueError('Matching feedforward estimate required')
    def command(s):return driver.pi.command(p,memory,profile,s,length=length,travel=travel,mass=mass,motion_authorized=True,acceleration_mass=start['controller_acceleration_mass_kg'])
    y,rhs,_=core.d.interval(m,state.drive,request=command(state.drive),clutch_capacity=120.,brake_capacity=None,fixed=fixed,environment=env);rhs(y)
    rows=[];joins=[];zero=0;failure=None;peak_energy=0.
    try:
        while state.drive.time<expected.drive.time-1e-12:
            now=state.drive.time
            if time.perf_counter()-began>1200:raise RuntimeError('Integral replay wall budget')
            tick=profile.start_s+index*p.sample_s
            if now>=tick-1e-12:
                if abs(now-tick)>1e-10:raise RuntimeError('Replay control clock skipped')
                q=profile.target(float(tick),length,travel)[0]
                memory=memory.update(p,float(tick),state.drive.q[6]-q,active=now<profile.motor_stop-1e-12);index+=1
            end=min(now+.01,profile.start_s+index*p.sample_s,expected.drive.time,*[b for b in (profile.motion_end,) if b>now+1e-12])
            state,row=core.stiff.advance(m,env,state,end-now,fixed=fixed,command=command,clutch_capacity=120.,brake_capacity=None,isolated=False,tolerance=start['tolerance'],maximum_step=.001,mechanical_jacobian=jacobian)
            rows.append(row);join=None
            if row['event'] and row['event'].startswith(('brake_','clutch_')):
                state,join=core.events.transition(m,env,state,row['event'],caps=(120.,None),fixed=fixed,request=command(state.drive),isolated=False,bracket_s=1e-8 if start['tolerance']==1e-7 else 5e-9);joins.append(join)
            elif row['event']:raise RuntimeError('Unexpected replay terminal: '+row['event'])
            zero=driver.progress(now,state.drive.time,row,join,zero)
            peak_energy=max(peak_energy,abs(core.h.accounted(m,state)+env.potential(state.drive.q)-energy))
            if peak_energy>1e-5:raise RuntimeError('Replay energy gate')
        # The original driver processes this control tick before saving motor-stop.
        tick=profile.start_s+index*p.sample_s
        if abs(state.drive.time-tick)>1e-10:raise ValueError('Exact final control tick required')
        memory=memory.update(p,float(tick),state.drive.q[6]-profile.target(float(tick),length,travel)[0],active=False);index+=1
    except Exception as error:failure=repr(error)
    exact=core.restart.canonical(asdict(state))==core.restart.canonical(asdict(expected))
    memory_exact=asdict(memory)==target['controller_memory'] and index==target['controller_sample_index']
    unchanged=contract.current_manifest(manifest,driver.sources(),driver.core.restart.ROOT)
    result=dict(passed=failure is None and exact and memory_exact and unchanged,failure=failure,
        exact_physical_state_match=exact,exact_controller_memory_match=memory_exact,maximum_energy_error_J=peak_energy,
        start_s=start['controller_memory']['time_s'],end_s=state.drive.time,elapsed_s=time.perf_counter()-began,intervals=rows,joins=joins,
        source_manifest=manifest,sources_unchanged=unchanged,mechanical_jacobian=jacobian,inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [*paths,Path(__file__),Path(contract.__file__)]},
        scope='Actual fresh-process motion/settling checkpoint replay, with accepted-tick integral memory. Not sensor or all-phase qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('intervals','joins','source_manifest','inputs')},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    raise SystemExit(0 if run(args.directory,args.output)['passed'] else 1)
