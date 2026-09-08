"""Gear compliance/backlash, thermal and torque-speed refinement campaign."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r07_motor_gear as m


def main():
    out=ROOT/'results/r07'; out.mkdir(parents=True,exist_ok=True)
    cases=[]
    for backlash in (0.,.002,.02):
        model=m.Model(backlash=backlash); refinements=[]
        for count in (100,200,400,800,3200):
            state=m.initial(model)
            for tick in range(count):
                request=5 if tick<count//2 else -5
                state=m.step(model,state,request,.1,48,.1/count)
            _,row=m.evaluate(model,state,-5,.1,48)
            refinements.append({'steps':count,'output_angle':state[1],
                                'energy_residual':row['mechanical']+row['thermal']-state[6]+state[7]+state[8],
                                'motor_temperature':state[4],'gear_temperature':state[5]})
        errors=[abs(r['output_angle']-refinements[-1]['output_angle']) for r in refinements[:-1]]
        cases.append({'backlash':backlash,'refinement':refinements,'errors':errors})
    gates={'all_energy_residuals_bounded':all(abs(r['energy_residual'])<1e-4 for c in cases for r in c['refinement']),
           'each_backlash_case_refines':all(c['errors'][-1]<max(c['errors'][0]*.3,1e-10) for c in cases),
           'fine_energy_residuals':all(abs(c['refinement'][-1]['energy_residual'])<1e-6 for c in cases),
           'thermal_response':all(c['refinement'][-1]['motor_temperature']>25 for c in cases)}
    report={'checkpoint':'R07','passed':all(gates.values()),'gates':gates,'cases':cases,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'src/odm_sim/r07_motor_gear.py')}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
