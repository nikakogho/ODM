"""R13.a integration evidence; does not declare R13 complete."""
from dataclasses import replace
import json
from pathlib import Path
import random
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.tests.test_r13_body_cable import fixture,momentum
from simulation.src.odm_sim import r13_body_cable as m


def trial(dt,mounted):
    model,s=fixture(mounted); initial=m.evaluate(model,s)['energy']; p0,l0=momentum(model,s)
    for _ in range(round(.002/dt)): s=m.step(model,s,dt)
    row=m.evaluate(model,s); p,l=momentum(model,s)
    return {'dt':dt,'mounted':mounted,'energy_error':abs(row['energy']+s.cable.heat+s.connector_heat+s.body_heat-s.constraint_work-initial),
            'linear_error':float(np.linalg.norm(p-p0)),'angular_error':float(np.linalg.norm(l-l0)),
            'body':s.body,'cable_positions':s.cable.positions,'cable_velocities':s.cable.velocities,
            'constraint_gap':row['body'].joint_position_gap_m}


def main():
    out=ROOT/'results/r13a'; out.mkdir(parents=True,exist_ok=True)
    rows=[trial(dt,mounted) for mounted in (False,True) for dt in (1e-5,5e-6,2.5e-6)]
    refinements=[]
    for start in (0,3):
        changes=[float(np.max(abs(np.asarray(rows[i]['cable_velocities'])-np.asarray(rows[i+1]['cable_velocities'])))) for i in (start,start+1)]
        refinements.append(changes)
    rng=random.Random(1301); restart=True; cases=50
    for _ in range(cases):
        model,s=fixture(rng.choice((False,True)))
        s=replace(s,cable=replace(s.cable,velocities=tuple((rng.uniform(-.01,.01),rng.uniform(-.01,.01),rng.uniform(-.01,.01)) for _ in s.cable.positions)))
        for _ in range(rng.randrange(1,6)): s=m.step(model,s,2e-6)
        recovered=m.restore(model,json.loads(json.dumps(m.snapshot(model,s))))
        restart=restart and m.step(model,s,2e-6)==m.step(model,recovered,2e-6)
    gates={'energy':max(r['energy_error'] for r in rows)<1e-7,'linear':max(r['linear_error'] for r in rows)<1e-8,
           'angular':max(r['angular_error'] for r in rows)<1e-8,'joint_gap':max(r['constraint_gap'] for r in rows)<1e-8,
           'random_full_restarts_exact':restart,'velocity_refines':all(b<a*.6 and b<2e-6 for a,b in refinements)}
    report={'checkpoint':'R13.a only','R13_complete':False,'passed':all(gates.values()),'gates':gates,'rows':rows,
            'restart_cases':cases,'velocity_refinement_changes':refinements,'sources':m.source_manifest()}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'energy':[r['energy_error'] for r in rows]}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
