"""Moving-material closed-system inertia and tangential transfer preflight."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_ale_lagrange as m


def trial(dt):
    model=m.Model(length=25.,density=.015,ea=2.5e6,carrier_mass=160.,mu_static=.3,mu_kinetic=.2)
    s=m.State((0.,12.505,25.01,12.5,0.),(0.,0.,0.,0.,2.)); tension=model.ea*(25.01/25-1)
    forces=(-tension,0.,tension,0.,0.); initial=m.evaluate(model,s,forces); error=momentum=0.
    for _ in range(round(.002/dt)):
        s=m.step(model,s,dt,forces); row=m.evaluate(model,s,forces)
        error=max(error,abs(row['energy']+s.contact_heat-s.work-initial['energy']))
        momentum=max(momentum,abs(row['linear_momentum']-initial['linear_momentum']))
    return {'dt':dt,'energy_error':error,'momentum_error':momentum,'q':s.q,'v':s.v,'contact_heat':s.contact_heat,
            'material_mass':row['material_mass'],'configuration':vars(model)}


if __name__=='__main__':
    out=ROOT/'results/r13d-preflight'; out.mkdir(parents=True,exist_ok=True)
    rows=[trial(dt) for dt in (2e-5,1e-5,5e-6)]
    changes=[max(abs(a-b) for a,b in zip(x['v'],y['v'])) for x,y in zip(rows,rows[1:])]
    gates={'closed_energy':max(r['energy_error'] for r in rows)<1e-5,'closed_momentum':max(r['momentum_error'] for r in rows)<1e-8,
           'material_mass':all(r['material_mass']==.375 for r in rows),'refinement':changes[-1]<max(1e-8,changes[0]*.6)}
    paths=(Path(__file__),ROOT/'src/odm_sim/r13_ale_lagrange.py',ROOT/'src/odm_sim/r13_contact_mobility.py')
    report={'checkpoint':'R13.d 1D closed-system preflight only','R13_complete':False,'passed':all(gates.values()),'gates':gates,'rows':rows,'changes':changes,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report)); raise SystemExit(0 if report['passed'] else 1)
