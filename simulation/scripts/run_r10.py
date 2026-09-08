"""Planar ALE transport, sag and obstacle-contact verification campaign."""
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r10_planar_cable as m


def transport(n,abrupt=False):
    model=m.Model(cells=n,gravity=(0.,0.),viscosity=0)
    p=tuple((1.03*i/n,.01*math.sin(math.pi*i/n) if abrupt else .01*(1-math.cos(2*math.pi*i/n))) for i in range(n+1))
    v=tuple((.02*math.cos((1 if abrupt else 2)*math.pi*i/n),0.) for i in range(n+1))
    state=m.State(0,1,p,v); initial=m.evaluate(model,state); count=200*n//8; dt=.005/count
    maximum=0.
    for _ in range(count):
        state=m.step(model,state,dt,wa=-.1,wb=.1,end_forces=((-3.,0.),(3.,0.)))
        row=m.evaluate(model,state,wa=-.1,wb=.1,end_forces=((-3.,0.),(3.,0.)))
        maximum=max(maximum,abs(row['energy']-initial['energy']-state.work-state.transport_energy+state.heat))
    return {'cells':n,'energy_discrepancy':maximum,'mass_residual':row['mass']-initial['mass']-.2*.2*.005,
            'momentum_residual':max(abs(row['momentum']-initial['momentum']-state.impulse))}


def contact(dt):
    model=m.Model(cells=16,pinned=(True,True),floor=.28); weight=model.rho*9.80665; p=[]; v=[]
    for i in range(17):
        s=i/16-.5
        p.append((math.asinh(weight*s)/weight+s/model.ea,.3+(math.sqrt(1+(weight*s)**2)-1)/weight+weight*s*s/(2*model.ea)))
        v.append((0.,-2*math.sin(math.pi*i/16) if 0<i<16 else 0.))
    state=m.State(0,1,tuple(p),tuple(v)); initial=m.evaluate(model,state)['energy']; maximum=peak=0.; snapshots=[]; trace=[]
    count=round(.1/dt)
    for tick in range(count):
        state=m.step(model,state,dt); row=m.evaluate(model,state)
        maximum=max(maximum,abs(row['energy']-initial-state.work-state.transport_energy+state.heat)); peak=max(peak,float(row['contact_force'][1]))
        if tick%max(1,count//5)==0 or tick==count-1: snapshots.append({'time':state.time,'positions':state.positions})
        if tick%max(1,count//100)==0: trace.append([state.time,float(row['contact_force'][1]),row['peak_tension']])
    return {'dt':dt,'peak_contact':peak,'energy_error':maximum,'heat':state.heat,'snapshots':snapshots,'trace':trace}


def main(out=None):
    out=out or ROOT/'results/r10'; out.mkdir(parents=True,exist_ok=True)
    moving=[transport(n) for n in (8,16,32,64)]; contacts=[contact(dt) for dt in (.0001,.00005,.000025)]
    abrupt=[transport(n,True) for n in (32,64,128,256)]
    abrupt_changes=[abs(b['energy_discrepancy']-a['energy_discrepancy']) for a,b in zip(abrupt,abrupt[1:])]
    gates={'transport_energy_refines':all(b['energy_discrepancy']<a['energy_discrepancy']*.8 for a,b in zip(moving,moving[1:])),
           'transport_mass_momentum':all(max(abs(r['mass_residual']),r['momentum_residual'])<1e-10 for r in moving),
           'physical_contact_occurs':all(r['peak_contact']>0 and r['heat']>0 for r in contacts),
           'contact_energy_resolved':contacts[-1]['energy_error']<1e-4,
           'abrupt_boundary_error_bounded':all(r['energy_discrepancy']<1e-4 for r in abrupt),
           'abrupt_boundary_error_estimate_converges':all(b<a*.7 for a,b in zip(abrupt_changes,abrupt_changes[1:])),
           'peak_contact_stabilizes':abs(contacts[-1]['peak_contact']-contacts[-2]['peak_contact'])<.01*contacts[-1]['peak_contact']}
    report={'checkpoint':'R10','passed':all(gates.values()),'gates':gates,'transport':moving,'contact':contacts,'abrupt_boundary':abrupt,
            'abrupt_boundary_limit':'nonzero transport-energy discrepancy retained as numerical uncertainty, never physical heat; assess at R12/R13',
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'src/odm_sim/r10_planar_cable.py')}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'transport':moving,'contact_peaks':[r['peak_contact'] for r in contacts],
                      'contact_energy':[r['energy_error'] for r in contacts]}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
