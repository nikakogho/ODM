"""Mesh/time verification for actual dynamic slack pickup and ALE reduction."""
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r09_slack_cable as m


def pickup(n,dt):
    model=m.termination.Model(cells=n,anchor=1.02,cable_viscosity=.01)
    s=m.termination.State(tuple(.99*(i+1)/n for i in range(n)),(0.,)*n)
    initial=m.nodal_evaluate(model,s,5)['energy']; maximum=0.; peak=0.; trace=[]
    count=round(.02/dt)
    for tick in range(count):
        s=m.nodal_step(model,s,dt,5); row=m.nodal_evaluate(model,s,5)
        maximum=max(maximum,abs(initial-row['energy']-s.heat-s.release_energy)); peak=max(peak,row['peak_tension'])
        if tick%max(1,count//100)==0: trace.append([s.time,row['peak_tension'],row['slack_cells'],s.positions[-1]])
    return {'cells':n,'dt':dt,'peak_force':peak,'maximum_energy_error':maximum,'endpoint':s.positions[-1],'trace':trace}


def wave(n):
    material=m.Material(); a=-.5; b=.5; duration=.01; feed=.5
    old=m.prior.Material(); exact=lambda s,t:m.prior.exact(old,s,t)
    values=[exact(a+(i+.5)/n,0) for i in range(n)]
    state=m.State(a,b,tuple(v[0] for v in values),tuple(v[1] for v in values),exact(a,0)[2])
    count=math.ceil(duration*(old.c+feed)*n/.4); dt=duration/count
    for tick in range(count):
        state,_=m.step(material,state,dt=dt,new_a=a-feed*(tick+1)*dt,new_b=b,
                       left_boundary=exact(state.a,tick*dt)[:2],right_boundary=exact(state.b,tick*dt)[:2])
    return sum(abs(l-exact(state.a+(i+.5)*state.ds,duration)[0]) for i,l in enumerate(state.stretches))/n


def main():
    out=ROOT/'results/r09'; out.mkdir(parents=True,exist_ok=True)
    mesh=[pickup(n,.00002*8/n) for n in (8,16,32,64,128,256)]
    time=[pickup(16,dt) for dt in (.00004,.00002,.00001,.000005)]
    waves=[wave(n) for n in (16,32,64,128)]
    gates={'taut_ALE_reduction_refines':all(b<a*.7 for a,b in zip(waves,waves[1:])),
           'pickup_energy_resolved':all(r['maximum_energy_error']<2e-5 for r in mesh+time),
           'pickup_peak_mesh_stabilizes':abs(mesh[-1]['peak_force']-mesh[-2]['peak_force'])<.1*mesh[-1]['peak_force'],
           'pickup_peak_time_stabilizes':abs(time[-1]['peak_force']-time[-2]['peak_force'])<.01*time[-1]['peak_force']}
    report={'checkpoint':'R09','passed':all(gates.values()),'gates':gates,'mesh':mesh,'time':time,'taut_wave_errors':waves,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'src/odm_sim/r09_slack_cable.py')}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'wave_errors':waves,'mesh_peaks':[r['peak_force'] for r in mesh],
                      'time_peaks':[r['peak_force'] for r in time],'max_energy':max(r['maximum_energy_error'] for r in mesh+time)}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
