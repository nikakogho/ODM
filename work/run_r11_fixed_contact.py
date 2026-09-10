"""Retain fixed-material collision/relaxation refinement evidence."""
import hashlib,json,time,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work import r11_fixed_contact_fixture as f
from simulation.scripts.run_regression import manifest
out=Path('work/r11-fixed-contact-v1')
if out.exists():raise ValueError('Refusing overwrite')
def sources():return dict(repository=manifest(),work={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('work').glob('*.py')})
before=sources();out.mkdir();rows=[];start=time.perf_counter()
for dt in (2e-5,1e-5):
    m=f.Model(cells=9,rho=.1);s=f.initial(4);r=f.evaluate(m,s);energy=r['energy'];momentum=r['momentum'];angular=r['angular_momentum']
    maximum=mp=mh=0.;frames=[]
    for k in range(round(.05/dt)):
        s=f.step(m,s,dt);r=f.evaluate(m,s)
        maximum=max(maximum,abs(r['energy']+s.heat-energy));mp=max(mp,float(np.linalg.norm(r['momentum']-momentum)));mh=max(mh,float(np.linalg.norm(r['angular_momentum']-angular)))
        if k%100==0:frames.append(dict(time=s.time,heat=s.heat,energy_error=r['energy']+s.heat-energy,positions=s.positions))
    rows.append(dict(dt=dt,maximum_energy_error=maximum,maximum_momentum_error=mp,maximum_angular_momentum_error=mh,heat=s.heat,positions=s.positions,velocities=s.velocities,frames=frames))
diff=dict(position=float(np.max(np.abs(np.asarray(rows[0]['positions'])-rows[1]['positions']))),velocity=float(np.max(np.abs(np.asarray(rows[0]['velocities'])-rows[1]['velocities']))))
passed=all(r['maximum_energy_error']<1e-6 and r['maximum_momentum_error']<1e-10 and r['maximum_angular_momentum_error']<1e-10 for r in rows) and diff['position']<1e-6 and diff['velocity']<1e-5
report=dict(passed=passed and before==sources(),sources_unchanged=before==sources(),source_manifest=before,rows=rows,differences=diff,wall_seconds=time.perf_counter()-start,scope='Fixed material contact fixture only; no ALE join')
(out/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('rows','source_manifest')})
