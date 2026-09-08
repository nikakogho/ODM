"""Threshold-adjacent mechanical limiter campaign with frozen selected inputs."""
from dataclasses import replace, asdict
import hashlib
import argparse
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


def prepare():
    model,state=fixture(); controls=m.topology.Controls(duty=.1)
    links=tuple(replace(x,static_capacity=10.,kinetic_capacity=8.) for x in model.dry_links)
    model=replace(model,dry_links=links); state=replace(state,rotor_speeds=(32.,2.,2.))
    first=float(abs(m.evaluate(model,state,controls)['contact_forces'][-1]))
    later=float(abs(m.evaluate(model,m.step(model,state,1e-6,controls),controls)['contact_forces'][-1]))
    if later<=first: raise RuntimeError('threshold-adjacent fixture does not have a rising torque')
    capacity=(first+later)/2
    model=replace(model,dry_links=(links[0],replace(links[1],static_capacity=capacity,kinetic_capacity=.8*capacity)),limiter_link=1)
    return model,state,controls,{'initial_required_torque':first,'later_required_torque':later,'selected_capacity':capacity,
                               'purpose':'Deliberately threshold-adjacent numerical stress case, not a selected physical limiter rating.'}


def run(model,start,controls,dt,tolerance):
    state=start; initial=m.accounted(model,state); trace=[]; failure=None; resumed=None; begin=time.perf_counter(); steps=round(2e-6/dt)
    for i in range(steps+1):
        row=m.evaluate(model,state,controls)
        trace.append({'time':state.material.time,'limiter_torque':float(row['contact_forces'][-1]),'tripped':state.limiter_tripped,
                      'energy_error':m.accounted(model,state)-initial,'relative_speed':state.rotor_speeds[2]-state.material.v[14]})
        if i==steps//2: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==steps: break
        try: state=m.step(model,state,dt,controls,tolerance)
        except Exception as exc: failure={'type':type(exc).__name__,'reason':str(exc)}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,controls,tolerance)
        exact=resumed==state
    return {'dt':dt,'event_tolerance':tolerance,'failure':failure,'restart_exact':exact,'trace':trace,
            'bracket':state.limiter_trip_bracket,'final':m.base.packed(state),'elapsed_s':time.perf_counter()-begin}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args()
    out=args.output
    if out.exists() and any(out.iterdir()): raise RuntimeError('refusing to overwrite retained campaign evidence')
    out.mkdir(parents=True,exist_ok=True)
    before=manifest(); model,state,controls,selection=prepare()
    inputs={'model':asdict(model),'initial_state':asdict(state),'controls':asdict(controls),'selection':selection,
            'source_manifest':before,'physics_sources':m.sources(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for dt,tolerance in ((1e-6,1e-11),(.5e-6,1e-12)):
        row=run(model,state,controls,dt,tolerance); rows.append(row)
        (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
        print(dumps({k:row[k] for k in ('dt','failure','bracket','restart_exact','elapsed_s')}),flush=True)
    difference=float(np.max(abs(rows[0]['final']-rows[1]['final'])))
    gates={'complete':all(r['failure'] is None for r in rows),'restart_exact':all(r['restart_exact'] for r in rows),
           'localized_nonzero_trip':all(r['bracket'] is not None and 0<r['bracket'][0]<=r['bracket'][1]<1e-6 and r['bracket'][1]-r['bracket'][0]<=r['event_tolerance'] for r in rows),
           'post_trip_torque_zero':all(r['trace'][-1]['tripped'] and r['trace'][-1]['limiter_torque']==0. for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'refinement_under_1e_8':difference<1e-8,'inputs_unchanged':before==manifest()}
    report={'checkpoint':'R13.d mechanical limiter latch','R13_complete':False,'passed':all(gates.values()),'gates':gates,'rows':rows,
            'maximum_final_difference':difference,'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':'Short soft-material threshold-adjacent event test; not a physical part rating or supported retrieval.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({k:report[k] for k in ('passed','gates','maximum_final_difference')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
