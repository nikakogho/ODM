"""Common-stage powered material refinement; fixed topology only."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_powered_material as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_powered_material import fixture


def run(dt,mode):
    model,state=fixture(); initial=m.accounted(model,state)
    command=m.Command(.1 if mode=='pwm' else 0.,mode=mode)
    trace=[]; failure=None; start=time.perf_counter(); resumed=None; steps=round(.0001/dt)
    for i in range(steps+1):
        row=m.evaluate(model,state,command)
        trace.append({'time':state.material.time,'current':state.electrical.current,'bus':state.electrical.bus,
                      'motor_speed':state.rotor_speeds[0],'gear_torque':row['mesh']['torque'],
                      'energy_error':m.accounted(model,state)-initial,'joint_gap':row['joint_gap'],
                      'friction_heat':state.friction_heat,'gear_heat':state.gear_heat,
                      'electrical_heat':m.electrical.heat(state.electrical)})
        if i==steps//2: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==steps: break
        try: state=m.step(model,state,dt,command,event_tolerance=1e-12)
        except Exception as exc:
            failure={'type':type(exc).__name__,'reason':str(exc)}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,command,event_tolerance=1e-12)
        exact=resumed==state
    return {'mode':mode,'dt':dt,'failure':failure,'restart_exact':exact,'elapsed_s':time.perf_counter()-start,
            'trace':trace,'events':state.events,'final':m.packed(state)}


if __name__=='__main__':
    out=ROOT/'results/r13d-powered-material/campaign'; out.mkdir(parents=True,exist_ok=True)
    source=m.sources(); rows=[]
    for mode in ('pwm','snubber'):
        for dt in (2e-6,1e-6):
            row=run(dt,mode); rows.append(row)
            (out/'partial.json').write_text(dumps({'rows':rows,'sources':source}),encoding='utf-8')
            print(dumps({k:row[k] for k in ('mode','dt','failure','restart_exact','elapsed_s')}),flush=True)
    differences={mode:float(np.max(abs(rows[i]['final']-rows[i+1]['final']))) for mode,i in (('pwm',0),('snubber',2))}
    gates={'complete':all(r['failure'] is None for r in rows),'restart_exact':all(r['restart_exact'] for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'joint_gap_under_1e_8_m':max(t['joint_gap'] for r in rows for t in r['trace'])<1e-8,
           'refinement_under_1e_7':max(differences.values())<1e-7,'sources_unchanged':source==m.sources()}
    report={'checkpoint':'R13.d fixed-topology powered material','R13_complete':False,'passed':all(gates.values()),
            'gates':gates,'maximum_final_differences':differences,'rows':rows,'sources':source,
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'0.1 ms soft-material powered reference; topology switching, limiter latch and supported ascent remain open.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({k:report[k] for k in ('passed','gates','maximum_final_differences')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
