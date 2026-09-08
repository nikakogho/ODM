"""Check optional battery summation through electrical topology boundaries."""
from dataclasses import replace,asdict
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_material_thermal import compiled_fixture
from simulation.scripts.run_regression import manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args()
    out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite event evidence')
    out.mkdir(parents=True); before=manifest(); cases=[]
    for reason in ('bms_discharge','dump_engage','diode_zero'):
        model,state=compiled_fixture(); controls=m.topology.Controls(duty=1.)
        if reason=='bms_discharge': model=replace(model,circuit=replace(model.circuit,discharge_limit=.001))
        elif reason=='dump_engage':
            model=replace(model,circuit=replace(model.circuit,dump_voltage=50.0001),dump_release_voltage=49.9)
            state=replace(state,electrical=replace(state.electrical,current=-2.))
        else:
            state=replace(state,electrical=replace(state.electrical,current=.001)); controls=m.topology.Controls(control_power=False)
        cases.append((reason,model,state,controls))
    inputs={'cases':[{'event':name,'model':asdict(model),'state':asdict(state),'controls':asdict(controls)} for name,model,state,controls in cases],
            'source_manifest':before,'physics_sources':m.sources(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for reason,model,start,controls in cases:
        states=[]; modes=[]; brackets=[]; restarts=[]
        for enabled in (False,True):
            current=replace(model,compensate_battery_updates=enabled)
            state=m.step(current,start,2e-6,controls,event_tolerance=1e-12)
            restored=m.restore(current,json.loads(dumps(m.snapshot(current,state))))
            restarts.append(restored==state and m.step(current,restored,1e-6,controls)==m.step(current,state,1e-6,controls))
            states.append(m.base.packed(state)); modes.append([x['reason'] for x in state.switch_events]); brackets.append(state.switch_events)
        row={'event':reason,'restart_exact':all(restarts),'same_events':modes[0]==modes[1],
             'expected_event':all(reason in x for x in modes),'max_difference':float(np.max(abs(states[0]-states[1]))),
             'events':brackets}; rows.append(row)
        (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8'); print(dumps(row),flush=True)
    gates={'exact_restarts':all(r['restart_exact'] for r in rows),'event_sequence_unchanged':all(r['same_events'] for r in rows),
           'expected_boundaries':all(r['expected_event'] for r in rows),'states_within_1e_10':max(r['max_difference'] for r in rows)<1e-10,
           'inputs_unchanged':before==manifest()}
    report={'passed':all(gates.values()),'R13_complete':False,'gates':gates,'rows':rows,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest()}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8'); print(dumps(gates)); raise SystemExit(0 if report['passed'] else 1)
