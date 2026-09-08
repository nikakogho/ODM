"""Stationary driven-guide numerical campaign; no passive feasibility claim."""
import hashlib
import json
import math
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_guide_boundary as g


def main():
    out=ROOT/'results/stage_12a3/guide'; out.mkdir(parents=True,exist_ok=True)
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_guide_boundary.py',ROOT/'src/odm_sim/stage12a3_ale_cable.py',ROOT/'src/odm_sim/stage12a3_transport.py']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    rows=[]; material=g.a.Material()
    for n in (16,32,64,128,256):
        count=800*n//16; dt=.04/count
        l=g.a.State(0,.5,(1.03,)*n,(0.,)*n,-.515); r=g.a.State(.5,1,(1.03,)*n,(0.,)*n,0)
        initial=l.inventory(material)['energy']+r.inventory(material)['energy']
        work=defect=0.; max_gap=max_momentum=max_balance=max_speed=0.; peak_force=0.; samples=[]
        for tick in range(count):
            cut=.5+.0002*math.sin(2*math.pi*(tick+1)/count)
            l,r,row=g.step(material,l,r,dt=dt,new_cut=cut)
            work+=row['external_work']; defect+=row['numerical_energy_defect']
            energy=l.inventory(material)['energy']+r.inventory(material)['energy']
            max_gap=max(max_gap,row['guide_position_error']); max_momentum=max(max_momentum,row['momentum_residual'])
            max_speed=max(max_speed,row['maximum_guide_speed_residual']); peak_force=max(peak_force,g.p.norm(row['reaction_on_guide']))
            max_balance=max(max_balance,abs(initial+work-energy-defect))
            if (tick+1)%(count//100)==0:
                samples.append({'time':(tick+1)*dt,'required_power':row['required_guide_power'],'reaction_magnitude':g.p.norm(row['reaction_on_guide']),
                    'left_tension':row['left_tension'],'right_tension':row['right_tension'],'work':work,'numerical_defect':defect})
        rows.append({'cells_per_span':n,'steps':count,'guide_gap':max_gap,'guide_speed_residual':max_speed,
            'momentum_residual':max_momentum,'energy_audit_residual':max_balance,'required_work':work,
            'numerical_energy_defect':defect,'peak_reaction':peak_force,'samples':samples})
    coarse,fine=rows[-2:]
    peak_change=abs(fine['peak_reaction']/coarse['peak_reaction']-1)
    power_error=sum(abs(a['required_power']-b['required_power']) for a,b in zip(coarse['samples'],fine['samples']))/100
    power_scale=max(abs(s['required_power']) for s in fine['samples'])
    rng=random.Random(120036); char_error=0
    for _ in range(5000):
        normal=rng.choice((-1,1)); w=rng.uniform(-.01,.01); strain=rng.uniform(.03,.1); v=rng.uniform(-.01,.01)
        stretch,velocity=g.boundary(material,(1+strain,v),normal=normal,w=w)
        char_error=max(char_error,abs(velocity+w*stretch),abs(velocity-normal*material.c*(stretch-1)-(v-normal*material.c*strain)))
    gates={'stationary_guide_below_1e_minus_10':all(max(r['guide_gap'],r['guide_speed_residual'])<1e-10 for r in rows),
        'momentum_below_1e_minus_10':all(r['momentum_residual']<1e-10 for r in rows),
        'energy_ledger_below_1e_minus_10':all(r['energy_audit_residual']<1e-10 for r in rows),
        'finest_reaction_change_below_five_percent':peak_change<.05,
        'finest_power_waveform_change_below_ten_percent':power_error/power_scale<.1,
        'numerical_defect_refines':all(0<=b['numerical_energy_defect']<.8*a['numerical_energy_defect'] for a,b in zip(rows,rows[1:])),
        'characteristic_stress_below_1e_minus_10':char_error<1e-10,
        'sources_unchanged':all(sha(ROOT/p)==h for p,h in sources.items())}
    report={'status':'DRIVEN_GUIDE_BENCHMARK_QUALIFIED' if all(gates.values()) else 'DRIVEN_GUIDE_BENCHMARK_FAILED',
        'gates':gates,'refinements':rows,'peak_reaction_fraction_change':peak_change,'power_waveform_normalized_change':power_error/power_scale,
        'characteristic_cases':5000,'characteristic_maximum_error':char_error,'sources':sources,
        'passive_guide_verified':False,'actuator_feasible':False,'timeline_enabled':False,'hardware_predictive':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('sources','refinements')}))
    return 0 if all(gates.values()) else 1


if __name__=='__main__': raise SystemExit(main())
