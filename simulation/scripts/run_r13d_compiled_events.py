"""Reference/compiled common articulated brake-stop trajectory equivalence."""
from dataclasses import replace, asdict
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_articulated_hybrid as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_r13d_articulated_hybrid import fixture
from simulation.scripts.run_regression import manifest


def run(model,start):
    state=start; initial=m.accounted(model,state); trace=[]; failure=None; resumed=None; begin=time.perf_counter()
    for i in range(31):
        row=m.evaluate(model,state)
        trace.append({'time':state.material.time,'energy_error':m.accounted(model,state)-initial,'joint_gap':row['joint_gap'],
                      'rotor_speed':state.material.v[14],'friction_heat':state.friction_heat})
        if i==15: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==30: break
        try: state=m.step(model,state,1e-5,event_tolerance=1e-12)
        except Exception as exc: failure={'type':type(exc).__name__,'reason':str(exc)}; break
    exact=False
    if failure is None:
        for _ in range(15): resumed=m.step(model,resumed,1e-5,event_tolerance=1e-12)
        exact=resumed==state
    return {'backend':model.material.numerical_backend,'failure':failure,'restart_exact':exact,'trace':trace,
            'events':state.events,'final':m.packed(state),'elapsed_s':time.perf_counter()-begin}


if __name__=='__main__':
    out=ROOT/'results/r13d-compiled-hermite/event-campaign'; out.mkdir(parents=True,exist_ok=True)
    before=manifest(); model,state=fixture(); fast=replace(model,material=replace(model.material,numerical_backend='compiled'))
    inputs={'reference_model':asdict(model),'compiled_model':asdict(fast),'initial_state':asdict(state),'source_manifest':before,
            'runtime_sources':m.sources(),'dt':1e-5,'event_tolerance':1e-12,'steps':30,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for selected in (model,fast):
        row=run(selected,state); rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
        print(dumps({k:row[k] for k in ('backend','failure','restart_exact','elapsed_s')}),flush=True)
    difference=float(np.max(abs(rows[0]['final']-rows[1]['final'])))
    sequence=lambda row:[(e['reason'],e['before'],e['after']) for e in row['events']]
    same=sequence(rows[0])==sequence(rows[1]); timing=max((abs(a['time']-b['time']) for a,b in zip(rows[0]['events'],rows[1]['events'])),default=0.) if same else None
    gates={'complete':all(r['failure'] is None for r in rows),'restart_exact':all(r['restart_exact'] for r in rows),
           'same_nonempty_mode_sequence':same and bool(rows[0]['events']),
           'event_time_agreement_under_1e_9_s':timing is not None and timing<1e-9,
           'final_state_under_1e_7':difference<1e-7,'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'joint_gap_under_1e_8_m':max(t['joint_gap'] for r in rows for t in r['trace'])<1e-8,
           'rotor_stopped':all(abs(r['trace'][-1]['rotor_speed'])<1e-9 for r in rows),'inputs_unchanged':before==manifest()}
    report={'checkpoint':'R13.d compiled contact-event equivalence','R13_complete':False,'passed':all(gates.values()),'gates':gates,
            'maximum_final_difference':difference,'maximum_event_time_difference':timing,'rows':rows,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'Soft-material 0.3 ms articulated brake stop; elapsed times may include concurrent verification load and are not speedup evidence.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({k:report[k] for k in ('passed','gates','maximum_final_difference','maximum_event_time_difference')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
