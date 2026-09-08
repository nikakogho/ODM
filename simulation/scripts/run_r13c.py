"""Shared electrical/mechanical drive refinement and restart evidence."""
from dataclasses import replace
import json
from pathlib import Path
import random
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.tests.test_r13_drive_world import fixture
from simulation.src.odm_sim import r13_drive_world as m


def trial(dt,fault):
    model,s=fixture(dt); initial=m.accounted(model,s); maximum=0.; peak_current=0.
    for i in range(round(.001/dt)):
        command=m.Command(duty=.2) if not fault or i*dt<.0005 else m.Command(control_power=False,brake=.8)
        s=m.step(model,s,command); maximum=max(maximum,abs(m.accounted(model,s)-initial)); peak_current=max(peak_current,abs(s.electrical.current))
    g=model.gear
    return {'dt':dt,'fault':fault,'energy_error':maximum,'peak_current':peak_current,'rotor_speeds':s.mechanical.rotor_speeds,
            'body':s.mechanical.body,'contact_heat':s.contact_heat,'motor_temperature':s.motor_temperature,'gear_temperature':s.gear_temperature,
            'thermal_error':max(abs(g.motor_capacity*(s.motor_temperature-g.ambient)+s.motor_cooling-s.electrical.motor_heat),
                                abs(g.gear_capacity*(s.gear_temperature-g.ambient)+s.gear_cooling-s.gear_heat))}


def main():
    out=ROOT/'results/r13c'; out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for fault in (False,True):
        for dt in (1e-5,5e-6,2.5e-6):
            row=trial(dt,fault); rows.append(row); print(json.dumps(row),flush=True)
    changes=[]
    for start in (0,3):
        changes.append([max(abs(a-b) for a,b in zip(rows[i]['rotor_speeds'],rows[i+1]['rotor_speeds'])) for i in (start,start+1)])
    restart=True; rng=random.Random(1303)
    for _ in range(20):
        model,s=fixture()
        for _ in range(rng.randrange(1,8)): s=m.step(model,s,m.Command(duty=rng.uniform(-.2,.2)))
        recovered=m.restore(model,json.loads(json.dumps(m.snapshot(model,s))))
        command=m.Command(duty=rng.uniform(-.2,.2),clutch=rng.choice((False,True)),brake=rng.random())
        restart &= m.step(model,s,command)==m.step(model,recovered,command)
    gates={'energy_budget':max(r['energy_error'] for r in rows)<1e-5,'thermal_balance':max(r['thermal_error'] for r in rows)<1e-7,
           'rotor_refines':all(b<a*.6 and b<.001 for a,b in changes),'restarts_exact':bool(restart)}
    report={'checkpoint':'R13.c drive connection only','R13_complete':False,'passed':all(gates.values()),'gates':gates,'rows':rows,
            'rotor_refinement_changes':changes,'restart_cases':20,'sources':m.sources()}
    (out/'summary-resolved.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'changes':changes}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
