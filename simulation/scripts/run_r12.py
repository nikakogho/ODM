"""R12 solver accuracy, guide patch resolution and performance evidence."""
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import sys
from time import perf_counter
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r12_linear_block as linear
from simulation.src.odm_sim import r12_contact_events as contacts
from simulation.src.odm_sim import r11_spatial_cable as cable


def network(n,dt,duration=.002):
    guides=(cable.Guide(center=(-.15,0.,0.),radius=.06,stiffness=5000,quadrature_order=8),
            cable.Guide(center=(.15,.01,0.),stiffness=5000,quadrature_order=8))
    model=cable.Model(cells=n,gravity=(0.,0.,0.),pinned=(True,True),guides=guides)
    p=tuple((-.3+.6*i/n,.06,.01*math.sin(2*math.pi*i/n)) for i in range(n+1))
    v=tuple((0.,-.1*math.sin(math.pi*i/n),.05*math.sin(math.pi*i/n)) if 0<i<n else (0.,0.,0.) for i in range(n+1))
    state=cable.State(0.,.6/1.02,p,v,impulse=(0.,0.,0.)); initial=cable.evaluate(model,state)['energy']
    peak=0.; error=0.; start=perf_counter()
    for _ in range(round(duration/dt)):
        state=cable.step(model,state,dt)
        row=cable.evaluate(model,state)
        peak=max(peak,max(np.linalg.norm(w['force_on_guide']) for w in model.additional_terms(state)['guide_wrenches']))
        error=max(error,abs(row['energy']+state.heat-initial))
    return {'cells':n,'dt':dt,'duration':duration,'seconds':perf_counter()-start,'peak_guide_force':float(peak),
            'energy_error':error,'midpoint':state.positions[n//2]}


def benchmark(n):
    model=linear.physical.Model(cells=n,length=25,ea=2.5e6,density=.015,stiffness=2e6,anchor=25.01,retention_force=10000)
    state=replace(model.equilibrium(),velocities=tuple(float(.001*np.sin(np.pi*(i+1)/n)) for i in range(n)))
    start=perf_counter(); block=linear.Block(model); block.transition(.001); setup=perf_counter()-start
    start=perf_counter(); current=state
    for _ in range(100): current=block.advance(current,.001)
    elapsed=perf_counter()-start
    direct=block.advance(state,.1)
    error=max(abs(a-b) for a,b in zip(current.positions+current.velocities,direct.positions+direct.velocities))
    start=perf_counter(); midpoint=state
    for _ in range(100): midpoint=linear.physical.step(model,midpoint,.001)
    midpoint_seconds=perf_counter()-start
    return {'cells':n,'setup_seconds':setup,'100_steps_seconds':elapsed,'midpoint_100_steps_seconds':midpoint_seconds,
            'semigroup_error':error,'energy_error':abs(linear.physical.inspect(model,current)['energy']+current.heat-linear.physical.inspect(model,state)['energy']),
            'midpoint_velocity_error':max(abs(a-b) for a,b in zip(midpoint.velocities,direct.velocities)),
            'admissibility':block.admissibility(state)}


def main():
    out=ROOT/'results/r12'; out.mkdir(parents=True,exist_ok=True)
    benchmarks=[benchmark(n) for n in (16,32,64)]
    print(json.dumps({'linear':benchmarks}),flush=True)
    mesh=[]
    for n in (16,32,64):
        row=network(n,.000005); mesh.append(row); print(json.dumps(row),flush=True)
    temporal=network(64,.0000025); print(json.dumps({'temporal':temporal}),flush=True)
    force_changes=[abs(a['peak_guide_force']-b['peak_guide_force']) for a,b in zip(mesh,mesh[1:])]
    relative=force_changes[-1]/mesh[-1]['peak_guide_force']
    gates={'stiff_linear_semigroup':max(b['semigroup_error'] for b in benchmarks)<1e-8,
           'stiff_linear_energy':max(b['energy_error'] for b in benchmarks)<1e-7,
           'guide_peak_mesh_refines':force_changes[-1]<force_changes[0] and relative<.1,
           'guide_peak_time_resolved':abs(temporal['peak_guide_force']-mesh[-1]['peak_guide_force'])/temporal['peak_guide_force']<.01,
           'guide_energy_budget':max(r['energy_error'] for r in mesh+[temporal])<1e-6}
    paths=[Path(__file__)]+[ROOT/'src/odm_sim'/name for name in ('r12_linear_block.py','r12_contact_events.py','r11_spatial_cable.py','r10_planar_cable.py')]
    report={'checkpoint':'R12','passed':all(gates.values()),'gates':gates,'linear':benchmarks,'mesh':mesh,'temporal':temporal,
            'last_relative_peak_change':relative,'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates}),flush=True)
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
