"""Frozen common-stage thermal partition and feedback refinement campaign."""
from dataclasses import replace, asdict
import hashlib
import argparse
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_material_thermal import compiled_fixture
from simulation.scripts.run_regression import manifest


def run(model,start,controls,dt):
    state=start; energy=m.accounted(model,state); partition=m.base.thermal_partition(model,state)
    trace=[]; failure=None; resumed=None; begin=time.perf_counter(); steps=round(.0001/dt)
    for i in range(steps+1):
        row=m.evaluate(model,state,controls)
        trace.append({'time':state.material.time,'motor_temperature':state.motor_temperature,'gear_temperature':state.gear_temperature,
                      'current':state.electrical.current,'winding_resistance':row['winding_resistance'],
                      'motor_cooling':state.motor_cooling,'gear_cooling':state.gear_cooling,
                      'energy_error':m.accounted(model,state)-energy,'partition_error':m.base.thermal_partition(model,state)-partition})
        if i==steps//2: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==steps: break
        try: state=m.step(model,state,dt,controls)
        except Exception as exc: failure={'type':type(exc).__name__,'reason':str(exc)}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,controls)
        exact=resumed==state
    return {'initial_motor_temperature':start.motor_temperature,'dt':dt,'failure':failure,'restart_exact':exact,
            'trace':trace,'final':m.base.packed(state),'elapsed_s':time.perf_counter()-begin}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args()
    out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite existing thermal evidence')
    out.mkdir(parents=True)
    before=manifest(); model,state=compiled_fixture(); model=replace(model,motor_resistance_temperature_coefficient=.004)
    controls=m.topology.Controls(duty=.1); starts=[replace(state,motor_temperature=a,gear_temperature=b) for a,b in ((80.,50.),(10.,15.))]
    inputs={'model':asdict(model),'initial_states':[asdict(s) for s in starts],'controls':asdict(controls),'source_manifest':before,
            'physics_sources':m.sources(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for start in starts:
        for dt in (2e-6,1e-6):
            row=run(model,start,controls,dt); rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
            print(dumps({k:row[k] for k in ('initial_motor_temperature','dt','failure','restart_exact','elapsed_s')}),flush=True)
    differences=[float(np.max(abs(rows[i]['final']-rows[i+1]['final']))) for i in (0,2)]
    gates={'complete':all(r['failure'] is None for r in rows),'restart_exact':all(r['restart_exact'] for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'thermal_partition_under_1e_8_J':max(float(np.max(abs(t['partition_error']))) for r in rows for t in r['trace'])<1e-8,
           'refinement_under_1e_8':max(differences)<1e-8,
           'hot_cools_cold_absorbs_environment_heat':all(r['trace'][-1]['motor_cooling']>0 for r in rows[:2]) and all(r['trace'][-1]['motor_cooling']<0 for r in rows[2:]),
           'inputs_unchanged':before==manifest()}
    report={'checkpoint':'R13.d common thermal feedback','R13_complete':False,'passed':all(gates.values()),'gates':gates,'rows':rows,
            'maximum_final_differences':differences,'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'0.1 ms hot/cold partition check with provisional coefficients; not long-duration warm-up, temperature supervision or measured motor validation.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({k:report[k] for k in ('passed','gates','maximum_final_differences')})); raise SystemExit(0 if report['passed'] else 1)
