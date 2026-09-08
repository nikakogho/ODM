"""Source/input-frozen power-loss event refinement in the common material state."""
from dataclasses import replace, asdict
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_switched_material import fixture
from simulation.scripts.run_regression import manifest


def run(model,start,controls,dt,tolerance):
    state=start; initial=m.accounted(model,state); trace=[]; failure=None; resumed=None
    begin=time.perf_counter(); steps=round(2e-6/dt)
    for i in range(steps+1):
        trace.append({'time':state.material.time,'current':state.electrical.current,'bus':state.electrical.bus,
                      'mode':state.branches.motor_mode,'energy_error':m.accounted(model,state)-initial,
                      'projection_work':state.electrical_projection_work})
        if i==steps//2: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==steps: break
        try: state=m.step(model,state,dt,controls,tolerance)
        except Exception as exc:
            failure={'type':type(exc).__name__,'reason':str(exc)}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,controls,tolerance)
        exact=resumed==state
    return {'dt':dt,'event_tolerance':tolerance,'failure':failure,'restart_exact':exact,'elapsed_s':time.perf_counter()-begin,
            'trace':trace,'events':state.switch_events,'final':m.base.packed(state),'projection_work':state.electrical_projection_work}


if __name__=='__main__':
    out=ROOT/'results/r13d-switched-material/campaign'; out.mkdir(parents=True,exist_ok=True)
    model,state=fixture(); state=replace(state,electrical=replace(state.electrical,current=.01))
    controls=m.topology.Controls(control_power=False); before=manifest(); source=m.sources()
    frozen={'model':asdict(model),'initial_state':asdict(state),'controls':asdict(controls),'source_manifest':before,
            'physics_sources':source,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(frozen),encoding='utf-8'); rows=[]
    for dt,tolerance in ((1e-6,1e-11),(.5e-6,1e-11),(.5e-6,1e-12),(.5e-6,1e-13)):
        row=run(model,state,controls,dt,tolerance); rows.append(row)
        (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
        print(dumps({k:row[k] for k in ('dt','event_tolerance','failure','restart_exact','elapsed_s')}),flush=True)
    differences=[float(np.max(abs(a['final']-b['final']))) for a,b in zip(rows,rows[1:])]
    events=[next((x for x in r['events'] if x['reason']=='diode_zero'),None) for r in rows]
    gates={'complete':all(r['failure'] is None for r in rows),'restart_exact':all(r['restart_exact'] for r in rows),
           'diode_extinguished':all(r['trace'][-1]['current']==0. and r['trace'][-1]['mode']=='open' for r in rows),
           'localized_events':all(x is not None and x['time']-x['bracket_start']<=r['event_tolerance'] for x,r in zip(events,rows)),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'state_refinement_under_1e_8':max(differences)<1e-8,
           'projection_decreases_with_event_refinement':abs(rows[-1]['projection_work'])<=abs(rows[-2]['projection_work']),
           'all_inputs_unchanged':before==manifest(),'physics_sources_unchanged':source==m.sources()}
    report={'checkpoint':'R13.d localized electrical switching','R13_complete':False,'passed':all(gates.values()),
            'gates':gates,'final_differences':differences,'rows':rows,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'Two microsecond soft-material power-loss extinction reference; not full operational/fault qualification.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({k:report[k] for k in ('passed','gates','final_differences')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
