"""Dynamic connector modal-reference and release-event refinement campaign."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r04_termination as m


def main():
    out=ROOT/'results/r04'; out.mkdir(parents=True,exist_ok=True)
    rows=[]; events=[]
    model=m.Model(cable_viscosity=0,damping=0)
    equilibrium=model.equilibrium(); velocity=np.zeros(8); velocity[-1]=.1
    initial=replace(equilibrium,velocities=tuple(map(float,velocity)))
    mass,k,_,_,_=model.operators(); root=np.sqrt(mass)
    eigen,q=np.linalg.eigh(k/root[:,None]/root[None,:]); omega=np.sqrt(eigen)
    exact=np.array(equilibrium.positions)+(q@(np.sin(omega*.01)/omega*(q.T@(root*velocity))))/root
    for count in (10,20,40,80):
        s=initial
        for _ in range(count): s=m.step(model,s,.01/count)
        rows.append({'steps':count,'position_error':float(max(abs(np.array(s.positions)-exact))),
                     'energy_residual':m.inspect(model,s)['energy']-m.inspect(model,initial)['energy'],
                     'positions':s.positions})
    event_model=replace(model,retention_force=4.15)
    initial_event=replace(event_model.equilibrium(),velocities=(0.,)*7+(-1.,))
    for count in (1,2,4,8,16):
        s=initial_event
        for _ in range(count): s=m.step(event_model,s,.001/count)
        events.append({'steps':count,'release_time':s.release_time,
                       'energy_residual':m.inspect(event_model,s)['energy']+s.heat+s.release_energy-m.inspect(event_model,initial_event)['energy']})
    errors=[abs(e['release_time']-events[-1]['release_time']) for e in events[:-1]]
    gates={'second_order_modal_reference':all(b['position_error']<a['position_error']*.3 for a,b in zip(rows,rows[1:])),
           'energy_balance':max(abs(r['energy_residual']) for r in rows+events)<1e-10,
           'event_time_refines':errors[-1]<errors[0]*.1,
           'all_overload_events_localized':all(0<e['release_time']<.001 for e in events)}
    paths=(Path(__file__),ROOT/'src/odm_sim/r04_termination.py')
    report={'checkpoint':'R04','passed':all(gates.values()),'gates':gates,'modal_refinement':rows,'events':events,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
            'limits':'fixed-material taut 1D cable; stationary supports; release energy is unresolved failure energy, not asserted heat'}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
