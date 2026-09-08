"""Check cut fluxes against finite differences of finite material inventories."""
import hashlib
import json
import math
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_storage as s


def main():
    rng=random.Random(121004); maximum=0.
    cells=tuple(s.t.Cell.uniform(.2,tuple(rng.uniform(-2,2) for _ in range(3)),rng.uniform(.1,2)) for i in range(16))
    book=s.MaterialBook(1,cells,0,16)
    for _ in range(5000):
        a=rng.randrange(0,7)+rng.uniform(.1,.9); b=rng.randrange(8,16)+rng.uniform(.1,.9)
        ad=rng.uniform(-1,1); bd=rng.uniform(-1,1); flux=[0.]*5
        for coordinate,rate,normal in ((a,ad,-1),(b,bd,1)):
            cell=cells[int(coordinate)]; v=s.t.scale(cell.momentum,1/cell.mass)
            tangent=(1+math.sqrt(2*cell.strain_energy/100),0,0)
            cut=s.t.moving_cut(normal=normal,label_rate=rate,tangent=tangent,
                boundary_velocity=s.t.add(v,s.t.scale(tangent,rate)),density=cell.mass,ea=100)
            values=(cut['outward_mass_rate'],*cut['outward_momentum_rate'],cut['outward_energy_rate'])
            flux=[x+y for x,y in zip(flux,values)]
        h=1e-5; low=book.inventory(a-ad*h,b-bd*h); high=book.inventory(a+ad*h,b+bd*h)
        rate=[(y-x)/(2*h) for x,y in zip(low,high)]
        actual=(*rate[:4],rate[4]+rate[5])
        maximum=max(maximum,max(abs(x+y)/max(1,abs(x),abs(y)) for x,y in zip(actual,flux)))
    paths=[Path(__file__),ROOT/'src/odm_sim/stage12a3_storage.py',ROOT/'src/odm_sim/stage12a3_transport.py']
    report={'cases':5000,'seed':121004,'maximum_normalized_inventory_rate_residual':maximum,
            'threshold':1e-8,'passed':maximum<1e-8,'force_evolution_included':False,
            'sources':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    out=ROOT/'results/stage_12a3/storage'; out.mkdir(parents=True,exist_ok=True)
    (out/'cut-flux.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report)); return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
