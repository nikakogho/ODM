"""Short simultaneous dry-link stick/slip refinement and restart campaign."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_articulated_hybrid as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_dry_links import linked


def run(dt):
    model,state=linked()
    model=replace(model,dry_links=(replace(model.dry_links[0],static_capacity=2.,kinetic_capacity=1.5),model.dry_links[1]))
    state=replace(state,rotor_speeds=(2.01,2.))
    initial=m.accounted(model,state); trace=[]; resumed=None; failure=None; start=time.perf_counter()
    steps=round(2e-5/dt)
    for i in range(steps+1):
        row=m.evaluate(model,state)
        trace.append({'time':state.material.time,'energy_error':m.accounted(model,state)-initial,
                      'relative_speeds':(row['contact_incidence'].T@row['velocity'])[-2:],
                      'forces':row['contact_forces'][-2:],'modes':row['modes'],'joint_gap':row['joint_gap'],
                      'constraint_residual':row['constraint_residual'],'heat':state.friction_heat})
        if i==steps//2: resumed=m.restore(model,json.loads(dumps(m.snapshot(model,state))))
        if i==steps: break
        try: state=m.step(model,state,dt,event_tolerance=1e-12)
        except Exception as exc:
            failure={'type':type(exc).__name__,'reason':str(exc)}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,event_tolerance=1e-12)
        exact=resumed==state
    return {'dt':dt,'failure':failure,'restart_exact':exact,'elapsed_s':time.perf_counter()-start,
            'trace':trace,'events':state.events,'final':m.packed(state)}


if __name__=='__main__':
    out=ROOT/'results/r13d-dry-links/campaign'; out.mkdir(parents=True,exist_ok=True)
    source=m.sources(); rows=[]
    for dt in (2e-6,1e-6):
        row=run(dt); rows.append(row)
        (out/'partial.json').write_text(dumps({'rows':rows,'sources':source}),encoding='utf-8')
        print(dumps({k:row[k] for k in ('dt','failure','restart_exact','elapsed_s')}),flush=True)
    difference=float(np.max(abs(rows[0]['final']-rows[1]['final'])))
    gates={'complete':all(r['failure'] is None for r in rows),'restart_exact':all(r['restart_exact'] for r in rows),
           'events_present':all(bool(r['events']) for r in rows),'first_link_sticks':all(r['trace'][-1]['modes'][-2]==0 for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'joint_gap_under_1e_8_m':max(t['joint_gap'] for r in rows for t in r['trace'])<1e-8,
           'constraints_under_1e_8':max(t['constraint_residual'] for r in rows for t in r['trace'])<1e-8,
           'refinement_under_1e_7':difference<1e-7,'sources_unchanged':source==m.sources()}
    report={'checkpoint':'R13.d dry links','R13_complete':False,'passed':all(gates.values()),'gates':gates,
            'maximum_final_difference':difference,'rows':rows,'sources':source,
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'20 microsecond soft-material contact reference; no electrical join, limiter latch, or supported ascent.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({k:report[k] for k in ('passed','gates','maximum_final_difference')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
