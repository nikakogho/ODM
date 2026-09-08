"""Coupled rotor/carrier campaign with physical work and momentum ledgers."""
from dataclasses import replace
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.tests.test_r13_body_cable import fixture,momentum
from simulation.src.odm_sim import r13_body_cable as m


def trial(dt):
    model,s=fixture(True)
    rotors=(m.rotor.Rotor(.01),m.rotor.Rotor(.02,(1.,0.,0.),'lower'),m.rotor.Rotor(.015,(0.,1.,0.)))
    model=replace(model,rotors=rotors)
    case=replace(model.body.cases[0],initial_common_omega_rad_per_s=(.2,.3,.4))
    s=replace(s,body=m.body.initial_state(model.body,case),rotor_angles=(0.,)*3,rotor_speeds=(20.,-30.,40.))
    def total(state):
        p,l=momentum(model,state); kin=m.body._kinematics(model.body,state.body)
        for r,w in zip(rotors,state.rotor_speeds):
            suffix='l' if r.segment=='lower' else 'u'
            l+=np.asarray(m.body.rotate(kin['q'+suffix],r.axis))*r.inertia*w
        return p,l
    p0,l0=total(s); initial=m.evaluate(model,s)['energy']; errors=[]
    for _ in range(round(.001/dt)):
        s=m.step(model,s,dt,rotor_torques=(1.,-.5,.3))
        errors.append(abs(m.evaluate(model,s)['energy']+s.cable.heat+s.connector_heat+s.body_heat-s.constraint_work-s.rotor_work-initial))
    p,l=total(s)
    return {'dt':dt,'maximum_energy_error':max(errors),'linear_error':float(np.linalg.norm(p-p0)),
            'angular_error':float(np.linalg.norm(l-l0)),'body':s.body,'rotor_speeds':s.rotor_speeds,'rotor_work':s.rotor_work}


def main():
    out=ROOT/'results/r13b'; out.mkdir(parents=True,exist_ok=True)
    rows=[trial(dt) for dt in (1e-5,5e-6,2.5e-6)]
    changes=[max(abs(a-b) for a,b in zip(x['rotor_speeds'],y['rotor_speeds'])) for x,y in zip(rows,rows[1:])]
    gates={'coupled_energy':max(r['maximum_energy_error'] for r in rows)<1e-7,
           'angular_momentum':max(r['angular_error'] for r in rows)<1e-8,
           'linear_momentum':max(r['linear_error'] for r in rows)<1e-8,
           'rotor_refinement':changes[-1]<max(1e-11,changes[0]*.6)}
    report={'checkpoint':'R13.b rotor/carrier only','R13_complete':False,'passed':all(gates.values()),'gates':gates,
            'rows':rows,'refinement_changes':changes,'sources':m.source_manifest()}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
