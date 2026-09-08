"""Stress finite material partition, boundary reversals and exact restarts."""
import hashlib
import json
import math
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_storage as m


def main():
    out=ROOT/'results/stage_12a3/storage'; out.mkdir(parents=True,exist_ok=True)
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_storage.py',ROOT/'src/odm_sim/stage12a3_transport.py']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    sources={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    n=32; ds=.125
    initial=m.MaterialBook(ds,tuple(m.t.Cell.uniform(.2*ds,(1+.1*math.sin(i),0,0),.01*ds*(i+1)) for i in range(n)),0,1.)
    b=initial; rng=random.Random(121003); maximum=0.; restart_exact=True; rejected=0
    ledger={k:[0.]*6 for k in b.partitions()}; original=b.partitions(); samples=[]
    for tick in range(10000):
        a,z=sorted((rng.random()*b.length,rng.random()*b.length))
        b,f=b.move_cuts(a,z)
        for name in ledger:
            ledger[name]=[x+y for x,y in zip(ledger[name],f[name])]
            maximum=max(maximum,max(abs(v-o-w) for v,o,w in zip(b.partitions()[name],original[name],ledger[name])))
        if tick%50==0:
            restored=m.MaterialBook.restore(json.loads(json.dumps(b.snapshot())))
            restart_exact &= restored.snapshot()==b.snapshot()
            b=restored
            before=b.snapshot()
            try: b.move_cuts(0,b.length+.01)
            except m.t.p.EnergyError: rejected+=1
            restart_exact &= before==b.snapshot()
        if tick%100==0:
            parts=b.partitions(); samples.append({'step':tick,'start_m':a,'end_m':z,'active_mass_kg':parts['active'][0],
                'total_partition_mass_kg':sum(v[0] for v in parts.values())})
    back,_=b.move_cuts(initial.active_start,initial.active_end)
    gates={'inventory_ledger_below_1e_minus_10':maximum<1e-10,'restart_exact':restart_exact,
           'overpayout_rejected_200_times':rejected==200,'round_trip_exact':back==initial,
           'sources_unchanged':all(sha(ROOT/p)==h for p,h in sources.items())}
    report={'status':'FINITE_INVENTORY_QUALIFIED' if all(gates.values()) else 'FINITE_INVENTORY_FAILED',
            'gates':gates,'steps':10000,'seed':121003,'maximum_inventory_ledger_residual':maximum,
            'restart_count':200,'total_reference_length_m':initial.length,'total_mass_kg':sum(c.mass for c in initial.cells),
            'samples':samples,'source_manifest':sources,'geometry_force_coupling_enabled':False,
            'spool_rotational_energy_modeled':False,'hardware_predictive':False}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_manifest','samples')}))
    return 0 if all(gates.values()) else 1


if __name__=='__main__': raise SystemExit(main())
