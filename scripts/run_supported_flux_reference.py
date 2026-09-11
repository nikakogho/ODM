"""Short pre-attached full-weight reference, not human or full-duty validation."""
import argparse,json,time,sys,hashlib
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import flux_hybrid_checkpoint as checkpoint
h=checkpoint.hybrid


def fixture(cells):
    m=h.drive.Model();reel=h.drive.rigid.reel;rho=.015;ea=2.5e6;length=1.;gravity=9.81
    mechanical=replace(m.mechanical,cells=cells,dry_mass=160.,material=reel.f.Material(ea=ea,density=rho),gravity=(0.,-gravity,0.),winding=reel.storage.Winding())
    carrier=mechanical.dry_mass+rho*(mechanical.total_length-length)
    # Continuum static tension sampled at material cell centres, not a claim
    # that this non-well-balanced discretization preserves hydrostatics exactly.
    tension=gravity*(carrier+rho*length*(np.arange(cells)+.5)/cells)
    g=np.zeros((cells,3));g[:,1]=1+tension/ea
    m=replace(m,mechanical=mechanical);s=h.initial(m,length=length,speed=0.,gradient=(0.,1.,0.));y=np.array(s.physical)
    y[14:14+3*cells]=g.ravel();y[8:11]=length*g.mean(axis=0)
    force=gravity*(carrier+rho*length+mechanical.hook_mass);anchor=y[8:11]+np.array([0.,force/1e5,0.])
    m=replace(m,environment=h.drive.rigid.environment_port.Environment(anchor=tuple(map(float,anchor)),stiffness=1e5,damping=100.))
    return m,replace(s,physical=tuple(y))


def run(cells,scale,capacity=100.):
    m,s=fixture(cells);initial=np.array(s.physical);reference=h.accounted(m,s);start=time.perf_counter();dt=float(scale*.04/(cells*np.sqrt(2.5e6/.015)));maximum=0.;steps=0
    while s.time<.001:
        s=h.step(m,s,min(dt,.001-s.time),caps=(0.,capacity));maximum=max(maximum,abs(h.accounted(m,s)-reference));steps+=1
        if time.perf_counter()-start>120:raise RuntimeError('Declared 120 s case budget')
    y=np.array(s.physical);size=14+6*cells
    return dict(cells=cells,scale=scale,model=asdict(m),state=asdict(s),max_energy_error=maximum,body_displacement=float(np.linalg.norm(y[:3]-initial[:3])),body_speed=float(np.linalg.norm(y[3:6])),hook_displacement=float(np.linalg.norm(y[8:11]-initial[8:11])),payout=float(y[6]-initial[6]),brake_heat=float(y[size+14]),receiver_heat=float(y[-1]),steps=steps,elapsed_s=time.perf_counter()-start)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--capacity',type=float,default=100.);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**checkpoint.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};rows=[]
    for cells in (4,8,16):
        for scale in (1.,.5):
            row=run(cells,scale,a.capacity);row['brake_capacity_Nm']=a.capacity;rows.append(row);(a.output/f'{cells}-{scale}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k not in ('model','state')},flush=True)
    delta=max(float(np.max(abs(np.asarray(x['state']['physical'])-y['state']['physical']))) for x,y in zip(rows[::2],rows[1::2]))
    checks=dict(energy=max(r['max_energy_error'] for r in rows)<1e-6,temporal_refinement=delta<1e-6,brake_holds=all(r['payout']==0. and r['brake_heat']==0. for r in rows),small_short_reference_drift=max(r['body_displacement'] for r in rows)<1e-6,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest for p,digest in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,temporal_state_error=delta,source_manifest=sources,scope='1 ms pre-attached 160 kg lumped translating load; continuum static initial field. No articulated human, launch/capture, full travel or empirical validation. Static discretization drift remains measurable.')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
