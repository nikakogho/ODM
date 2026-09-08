"""Seeded common body/rotor/material/contact force-balance campaign."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_articulated_material as m
from simulation.src.odm_sim import r13_coulomb_traction as contact
from simulation.src.odm_sim.stage12a3_joined_cable import sources
from simulation.tests.test_r13_articulated_material import assembled_fixture

if __name__=='__main__':
    out=ROOT/'results/r13d-common-assembly'; out.mkdir(parents=True,exist_ok=True)
    before=sources(); start=time.perf_counter(); rng=np.random.default_rng(131610); rows=[]
    model,initial,lower,scenario=assembled_fixture()
    for k in range(100):
        v=rng.normal(size=len(initial.v))*.01; v[14]=float(rng.choice((-1,1))*rng.uniform(.5,3.))
        local=m.world.chain.consistent_state(model,(*initial.q[:9],0.,0.,0.,*initial.q[13:]),v)
        state=m.world.from_chart(local)
        lo=replace(lower,velocity=tuple(map(float,rng.normal(size=3)*.01)),omega=tuple(map(float,rng.normal(size=3)*.01)))
        axes=rng.normal(size=(2,3)); axes/=np.linalg.norm(axes,axis=1)[:,None]
        rotors=tuple(m.assembly.Rotor(float(rng.uniform(.001,.02)),tuple(map(float,a))) for a in axes)
        speeds=tuple(map(float,rng.normal(size=2)*3)); torques=tuple(map(float,rng.normal(size=2)*.02))
        try:
            row=m.evaluate(model,state,lo,scenario,contact.Contact(),rotors=rotors,speeds=speeds,torques=torques)
            rows.append({'case':k,'failure':None,'power_error':float(row['energy_rate']-row['external_power']-row['constraint_power']+row['friction_power_loss']+row['joint_heat_power']),
                         'force_residual':row['force_residual'],'constraint_residual':row['constraint_residual'],
                         'minimum_normal':row['minimum_normal_per_length'],'modes':row['modes'],'heat_power':row['friction_power_loss'],
                         'minimum_inertia_eigenvalue':float(np.linalg.eigvalsh(row['mass'])[0])})
        except Exception as exc:
            rows.append({'case':k,'failure':{'type':type(exc).__name__,'reason':str(exc)}})
    complete=all(r['failure'] is None for r in rows); accepted=[r for r in rows if r['failure'] is None]
    gates={'all_cases_complete':complete,'power_under_1e_8_W':complete and max(abs(r['power_error']) for r in accepted)<1e-8,
           'force_under_1e_8':complete and max(r['force_residual'] for r in accepted)<1e-8,
           'constraint_under_1e_8':complete and max(r['constraint_residual'] for r in accepted)<1e-8,
           'positive_inertia':complete and min(r['minimum_inertia_eigenvalue'] for r in accepted)>0.,
           'nonnegative_heat':complete and min(r['heat_power'] for r in accepted)>=0.,'sources_unchanged':before==sources()}
    report={'checkpoint':'R13.d common instantaneous assembly','R13_complete':False,'seed':131610,'rows':rows,'gates':gates,'passed':all(gates.values()),
            'sources':before,'script_hash':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'elapsed_s':time.perf_counter()-start,
            'scope':'Instantaneous randomized force balances; not supported trajectories or real parameter validation.'}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k] for k in ('passed','gates','elapsed_s')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
