"""One evolving articulated/material/rotor state through a finite brake stop."""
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
from simulation.src.odm_sim import r13_coulomb_traction as contact
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_articulated_material import assembled_fixture


def fixture():
    material,s,lower,body=assembled_fixture(); body=replace(m.physical.Body.from_scenario(body),gravity_m_per_s2=0.)
    material=replace(material,cable=replace(material.cable,gravity=(0.,0.,0.),rotor_inertia=.0001))
    chart=m.chain.State((*s.q[:9],0.,0.,0.,*s.q[13:]),s.v)
    material,chart=m.chain.refine_arc(material,chart,2); material,chart=m.chain.refine_spans(material,chart,2)
    s=m.world.from_chart(chart); v=list(s.v); v[14]=2.
    model=m.Model(material,body,contact.Contact(mu_static=.5,mu_kinetic=.3,brake_torque=1.),(m.physical.assembly.Rotor(.001),))
    state=m.State(replace(s,v=tuple(v)),lower,(0.,),(3.,))
    return model,state


def run(dt):
    model,state=fixture(); initial=m.evaluate(model,state); initial_energy=m.accounted(model,state); initial_p=initial['momenta']
    trace=[]; failure=None; resumed=None; start=time.perf_counter(); steps=round(.0003/dt)
    for i in range(steps+1):
        row=m.evaluate(model,state)
        trace.append({'time':state.material.time,'energy_error':m.accounted(model,state)-initial_energy,
                      'momentum_error':[float(np.linalg.norm(a-b)) for a,b in zip(initial_p,row['momenta'])],
                      'joint_gap':row['joint_gap'],'constraint_residual':row['constraint_residual'],
                      'rotor_speed':state.material.v[14],'friction_heat':state.friction_heat,'joint_heat':state.joint_heat,
                      'static_work':state.static_work,'projection_work':state.projection_work,'modes':state.modes,'events':len(state.events)})
        if i==steps//2: resumed=m.restore(model,json.loads(json.dumps(m.snapshot(model,state))))
        if i==steps: break
        try: state=m.step(model,state,dt,event_tolerance=1e-12)
        except Exception as exc:
            failure={'type':type(exc).__name__,'reason':str(exc),'last_returned_time':state.material.time}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,event_tolerance=1e-12)
        exact=state==resumed
    return {'dt':dt,'failure':failure,'restart_exact':exact,'elapsed_s':time.perf_counter()-start,'trace':trace,'final':m.packed(state).tolist(),'events':state.events}


if __name__=='__main__':
    out=ROOT/'results/r13d-articulated-hybrid'; out.mkdir(parents=True,exist_ok=True)
    before=m.sources(); script_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(); rows=[]
    for dt in (1e-5,5e-6):
        row=run(dt); rows.append(row)
        (out/'partial.json').write_text(json.dumps({'rows':rows,'sources':before,'script_hash':script_hash},indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:row[k] for k in ('dt','failure','restart_exact','elapsed_s')}),flush=True)
    complete=all(r['failure'] is None for r in rows); difference=float(np.max(abs(np.array(rows[0]['final'])-rows[1]['final'])))
    gates={'complete':complete,'restart_exact':all(r['restart_exact'] for r in rows),'rotor_stopped':complete and all(abs(r['trace'][-1]['rotor_speed'])<1e-9 for r in rows),
           'events_present':complete and all(r['events'] for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'momentum_under_1e_8':max(max(t['momentum_error']) for r in rows for t in r['trace'])<1e-8,
           'joint_gap_under_1e_8_m':max(t['joint_gap'] for r in rows for t in r['trace'])<1e-8,
           'refinement_under_1e_7':complete and difference<1e-7,'sources_unchanged':before==m.sources()}
    report={'checkpoint':'R13.d evolving common articulated hybrid','R13_complete':False,'passed':all(gates.values()),'gates':gates,'rows':rows,'maximum_final_state_difference':difference,
            'sources':before,'script_hash':script_hash,'scope':'Zero-gravity soft-material coupled reference; not supported ascent, actual drivetrain wiring, or physical validation.'}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
    print(dumps({'passed':report['passed'],'gates':gates,'maximum_final_state_difference':difference}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
