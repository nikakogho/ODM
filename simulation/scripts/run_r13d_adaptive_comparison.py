"""Bounded common-state cross-integrator/event/restart comparison."""
from dataclasses import replace,asdict
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m,r13_adaptive_trial as adaptive
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_material_thermal import compiled_fixture
from simulation.scripts.run_regression import manifest


def run(model,start,controls,dt,duration):
    state=start; begin=time.perf_counter(); initial=m.accounted(model,state); trace=[]
    steps=round(duration/dt)
    for i in range(steps+1):
        trace.append({'time':state.material.time,'energy_error':m.accounted(model,state)-initial,
                      'current':state.electrical.current,'bus':state.electrical.bus,'rotor_speed':state.rotor_speeds[0]})
        if i==steps//2: snapshot=json.loads(dumps(m.snapshot(model,state)))
        if i<steps: state=m.step(model,state,dt,controls,event_tolerance=1e-12)
    elapsed=time.perf_counter()-begin; restarted=m.restore(model,snapshot)
    for _ in range(steps-steps//2): restarted=m.step(model,restarted,dt,controls,event_tolerance=1e-12)
    return {'elapsed_s':elapsed,'trace':trace,'final':m.base.packed(state),'restart_exact':restarted==state,
            'mechanical_events':state.events,'switch_events':state.switch_events}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite adaptive evidence')
    out.mkdir(parents=True); before=manifest(); cases=[]
    model,state=compiled_fixture(); model=replace(model,compensate_battery_updates=True)
    cases.append(('smooth',model,state,m.topology.Controls(duty=.1),20e-6))
    cases.append(('diode',model,replace(state,electrical=replace(state.electrical,current=.01)),m.topology.Controls(control_power=False),2e-6))
    cases.append(('bms',replace(model,circuit=replace(model.circuit,discharge_limit=.001)),state,m.topology.Controls(duty=1.),4e-6))
    settings=adaptive.Settings(rtol=1e-9,atol=1e-12)
    inputs={'cases':[{'name':name,'model':asdict(mod),'state':asdict(s),'controls':asdict(c),'duration':d} for name,mod,s,c,d in cases],
            'adaptive_settings':asdict(settings),'source_manifest':before,'physics_sources':m.sources(),
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for name,mod,start,controls,duration in cases:
        for method,dt in (('rk4',.5e-6),('dop853',duration/2),('dop853_fine',duration/4)):
            selected=mod if method=='rk4' else replace(mod,adaptive=settings)
            try: row=run(selected,start,controls,dt,duration); failure=None
            except Exception as exc: row={}; failure={'type':type(exc).__name__,'reason':str(exc)}
            row.update(case=name,method=method,dt=dt,failure=failure); rows.append(row)
            (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
            print(dumps({k:row[k] for k in ('case','method','failure')}),flush=True)
    complete=all(r['failure'] is None for r in rows); differences=[]
    if complete:
        for i in (0,3,6):
            for j in (1,2): differences.append(float(np.max(abs(rows[i]['final']-rows[i+j]['final']))))
    gates={'all_runs_finished':complete,'sources_unchanged':before==manifest(),
           'exact_restarts':complete and all(r['restart_exact'] for r in rows),
           'cross_solver_state_under_1e_7':complete and max(differences)<1e-7,
           'energy_under_1e_8_J':complete and max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'same_electrical_sequence':complete and all([e['reason'] for e in rows[i]['switch_events']]==[e['reason'] for e in rows[i+j]['switch_events']] for i in (0,3,6) for j in (1,2))}
    report={'bounded_campaign_passed':all(gates.values()),'gates':gates,'rows':rows,'maximum_state_differences':differences,
            'R13_complete':False,'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'Short soft-material powered/event comparisons; no useful-duration or realistic-stiffness qualification.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8'); print(dumps(gates))
    raise SystemExit(0 if all(gates.values()) else 1)
