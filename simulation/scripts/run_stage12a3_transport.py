"""Conservative transport qualification, independent of force evolution."""
import hashlib
import json
import math
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_transport as m


def main():
    out=ROOT/'results/stage_12a3/transport'; out.mkdir(parents=True,exist_ok=True)
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_transport.py']
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    manifest={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    refinements=[]
    for n in (32,64,128,256):
        ds=1/n
        cells=tuple(m.Cell.uniform(ds,(1,0,0),ds*(2+math.sin(2*math.pi*(i+.5)/n))) for i in range(n))
        for _ in range(n//2): cells,_=m.advect(cells,speed=1,dt=.5/n,ds=ds,periodic=True)
        actual=[c.strain_energy/ds for c in cells]
        exact=[2+math.sin(2*math.pi*((i+.5)/n-.25)) for i in range(n)]
        refinements.append({'cells':n,'l1_error':sum(abs(a-b) for a,b in zip(actual,exact))*ds,
                            'profile':actual,'exact':exact})
    rng=random.Random(12003); maximum_residual=0.; minimum_mixing=0.
    cells=tuple(m.Cell.uniform(1,(i/8,0,0),i/8) for i in range(8))
    initial=m.totals(cells); ledger=[0.]*6
    for _ in range(10000):
        incoming=m.Cell.uniform(rng.uniform(.1,2),tuple(rng.uniform(-4,4) for j in range(3)),rng.random())
        cells,transfer=m.advect(cells,speed=rng.choice((-1,0,1)),dt=rng.random()+1e-10,ds=1,left=incoming,right=incoming)
        ledger=[a+b for a,b in zip(ledger,transfer)]
        maximum_residual=max(maximum_residual,max(abs(b-a-f) for a,b,f in zip(initial,m.totals(cells),ledger)))
        minimum_mixing=min(minimum_mixing,min(c.unresolved_kinetic for c in cells))
    guide=m.steady_guide(reference_speed=2,inlet_tangent=(1.1,0,0),outlet_tangent=(0,1.1,0),density=.2,ea=100)
    gates={'ledger_residual_below_1e_minus_9':maximum_residual<1e-9,
           'mixing_nonnegative_to_roundoff':minimum_mixing>=-1e-12,
           'first_order_refinement':all(b['l1_error']<.6*a['l1_error'] for a,b in zip(refinements,refinements[1:])),
           'finest_l1_below_0_01':refinements[-1]['l1_error']<.01,
           'guide_force_analytic':max(abs(a-b) for a,b in zip(guide['contact_force_on_cable'],(9.12,-9.12,0)))<1e-10,
           'sources_unchanged':all(sha(ROOT/p)==h for p,h in manifest.items())}
    report={'status':'TRANSPORT_SUBSTEP_QUALIFIED' if all(gates.values()) else 'TRANSPORT_SUBSTEP_FAILED',
            'gates':gates,'steps':10000,'seed':12003,'maximum_inventory_residual':maximum_residual,
            'minimum_unresolved_kinetic_j':minimum_mixing,'refinements':refinements,'guide_example':guide,
            'source_manifest':manifest,'timeline_enabled':False,'payout_force_coupling_complete':False,
            'hardware_predictive':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('refinements','source_manifest','guide_example')}))
    return 0 if all(gates.values()) else 1


if __name__=='__main__': raise SystemExit(main())
