"""Canonical N04 owned-state numerical integration probe, not a full mission."""
import argparse,json,time,unittest,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import n04_model as a


def run(output,config,*,duration=.002,dt=1e-5,backend='compiled',budget=600.):
    if output.exists():raise ValueError('Fresh output required')
    if not 0<duration<=.1 or not 0<dt<=1e-5:raise ValueError('Bounded N04 probe; useful mission belongs to N05')
    output.mkdir(parents=True);source=a.source_manifest();m,env,state,report=a.build(config,backend)
    schedule=[dict(time=0.,request=-100.,clutch_capacity=100.,brake_capacity=0.,isolated=False)]
    command={k:v for k,v in schedule[0].items() if k!='time'};base=a.energy(m,env,state)
    warm=time.perf_counter();a.h.step(m,state,dt,environment=env,**command);warm=time.perf_counter()-warm
    frames=[];clock=time.perf_counter();worst=0.;count=0;initial=state
    failure=None;roundtrip=False
    def frame():
        return dict(time=state.drive.time,q=state.drive.q,v=state.drive.v,circuit=state.drive.circuit,
            mode=state.drive.mode,energy_error_J=a.energy(m,env,state)-base,projection_work_J=state.projection_work)
    frames.append(frame())
    try:
        while state.drive.time<duration-1e-13:
            if time.perf_counter()-clock>budget:raise RuntimeError('Declared runtime review budget exceeded')
            state=a.h.step(m,state,min(dt,duration-state.drive.time),environment=env,**command);count+=1
            worst=max(worst,abs(a.energy(m,env,state)-base))
            if count%10==0:frames.append(frame())
        packet=a.pack(config,m,env,state,schedule,dt,base)
        restored=a.unpack(a.restart.canonical(packet));roundtrip=restored[3]==state
        if not roundtrip:raise RuntimeError('Restart roundtrip mismatch')
        (output/'restart.json').write_text(a.restart.canonical(packet),encoding='utf-8')
    except Exception as error:failure=repr(error)
    frames.append(frame());elapsed=time.perf_counter()-clock
    result=dict(completed=failure is None,failure=failure,backend=backend,duration_s=duration,dt_s=dt,
        steps=count,warmup_s=warm,elapsed_s=elapsed,wall_seconds_per_simulated_second=elapsed/max(state.drive.time,1e-30),
        energy_error_max_J=worst,energy_gate_J=1e-5,energy_pass=worst<=1e-5,
        restart_roundtrip=roundtrip,package=report,events=state.events,initial_state=asdict(initial),final_state=asdict(state),
        sources=source,sources_unchanged=source==a.source_manifest(),scope='N04 common-state 2 ms default numerical probe; not supported useful movement, launch or full-system acceptance')
    for name,obj in [('input',config),('model',asdict(m)),('summary',result),('frames',frames)]:
        (output/f'{name}.json').write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('initial_state','final_state','sources','package','events')},flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--config',type=Path)
    p.add_argument('--duration',type=float,default=.002);p.add_argument('--dt',type=float,default=1e-5);p.add_argument('--backend',choices=('compiled','reference'),default='compiled')
    p.add_argument('--tests',action='store_true');args=p.parse_args()
    config=json.loads(args.config.read_text(encoding='utf-8')) if args.config else a.reference()
    report=run(args.output,config,duration=args.duration,dt=args.dt,backend=args.backend)
    success=report['completed'] and report['energy_pass'] and report['sources_unchanged']
    if args.tests:
        with (args.output/'tests.log').open('w',encoding='utf-8') as log:
            tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_n04_model','scripts.test_n03_package','scripts.test_n02_feasibility','scripts.test_n_programme']))
        test_report=dict(tests=tests.testsRun,passed=tests.wasSuccessful(),failures=len(tests.failures),errors=len(tests.errors))
        (args.output/'tests.json').write_text(json.dumps(test_report,indent=2),encoding='utf-8');print(test_report,flush=True);success &= tests.wasSuccessful()
    raise SystemExit(0 if success else 1)
