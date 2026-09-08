"""Finite reel refinement and parameter uncertainty campaign."""
import hashlib
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r05_reel as m


def main():
    out=ROOT/'results/r05'; out.mkdir(parents=True,exist_ok=True)
    reel=m.Reel(); initial=m.State(10,5); rows=[]
    for count in (4,8,16,32,256):
        state=initial
        for _ in range(count): state=m.step(reel,state,.5,.5/count)
        rows.append({'steps':count,'length':state.length,'omega':state.omega,
                     'energy_residual':m.energy(reel,state)+state.advected_energy+state.impact_loss-m.energy(reel,initial)-state.work})
    errors=[abs(r['length']-rows[-1]['length']) for r in rows[:-1]]
    rng=random.Random(505); worst=0.; cases=[]
    for _ in range(200):
        reel=m.Reel(diameter=rng.uniform(.001,.006),density=rng.uniform(.005,.05),packing=rng.uniform(.5,.9))
        initial=m.State(rng.uniform(.001,.999)*reel.capacity,rng.uniform(-20,20))
        state=initial; torque=rng.uniform(-.1,.1)
        for _ in range(100): state=m.step(reel,state,torque,.001)
        residual=abs(m.energy(reel,state)+state.advected_energy+state.impact_loss-m.energy(reel,initial)-state.work)
        worst=max(worst,residual)
        cases.append({'capacity':reel.capacity,'initial_length':initial.length,'final_length':state.length,'residual':residual})
    gates={'fourth_order_refinement':all(b<a*.1 for a,b in zip(errors,errors[1:]) if a>1e-12),
           'random_energy_closure':worst<1e-8,
           'finite_inventory':all(0<=r['final_length']<=r['capacity'] for r in cases)}
    report={'checkpoint':'R05','passed':all(gates.values()),'gates':gates,'refinement':rows,'random_cases':cases,
            'maximum_random_energy_residual':worst,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'src/odm_sim/r05_reel.py')}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'errors':errors,'worst':worst}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
