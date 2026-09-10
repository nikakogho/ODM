"""Bounded articulated/chassis/cable force-transfer fixture, not human motion validation."""
import argparse,hashlib,json,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import body_winding_join as j,articulated_body as b
from experiments import variational_winding as w


def sources():
    paths=[Path(__file__),Path(j.__file__),Path(b.__file__),Path(w.__file__),Path(j.e.__file__),Path(j.contact.__file__),Path(j.routing.__file__),Path(j.e.dissipation.__file__),Path(j.e.bending.__file__),Path(j.e.self_contact.__file__),Path(j.e.self_contact.contact.__file__)]
    return {str(p.resolve().relative_to(Path.cwd())):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def run(output,dt,duration):
    if output.exists():raise ValueError('Refusing overwrite')
    if not 0<dt<=1e-4 or not 0<duration<=.2:raise ValueError('Bounded declared fixture domain')
    output.mkdir(parents=True);manifest=sources();started=time.perf_counter()
    person=b.Model((b.Segment(-1,40.,(4.,5.,4.)),b.Segment(0,80.,(8.,9.,8.),(0.,-.3,0.),(0.,.3,0.),10.,2.)),gravity=(0.,0.,0.))
    m=j.Model(w.Model(cells=2,ea=100.,dry_mass=40.),person,
              (j.Strap((.2,0.,.1),0,(.1,.1,0.),.3,100.,2.),j.Strap((-.2,0.,-.1),1,(-.1,0.,0.),.8,150.,3.)))
    q,v=j.initial(m,stretch=1.001);before=j.evaluate(m,q,v);heat=0.;now=0.;frames=[];maximum=dict(energy=0.,momentum=0.,angular_momentum=0.)
    while now<duration-1e-14:
        if time.perf_counter()-started>600:raise RuntimeError('Fixture wall budget exceeded')
        step=min(dt,duration-now);q,v,h,work=j.step(m,q,v,float(step));heat+=h;now+=step;row=j.evaluate(m,q,v)
        maximum['energy']=max(maximum['energy'],abs(row['energy']+heat-before['energy']))
        for name in ('momentum','angular_momentum'):maximum[name]=max(maximum[name],float(np.linalg.norm(row[name]-before[name])))
        if len(frames)==0 or now-frames[-1]['time']>=.001-1e-12 or now>=duration-1e-14:
            frames.append(dict(time=now,q=q.tolist(),v=v.tolist(),heat=heat,energy=row['energy'],strap_loads=row['strap_loads']))
    passed=maximum['energy']<1e-5 and maximum['momentum']<1e-7 and maximum['angular_momentum']<1e-7 and manifest==sources()
    report=dict(passed=passed,model=asdict(m),dt=dt,duration=duration,elapsed=time.perf_counter()-started,maximum=maximum,limits=dict(energy=1e-5,momentum=1e-7,angular_momentum=1e-7),source_manifest=manifest,sources_unchanged=manifest==sources(),final=frames[-1],scope='Zero-gravity free fixture; no electrical lifecycle, contact, pressure or measured body data')
    (output/'frames.json').write_text(json.dumps(frames));(output/'summary.json').write_text(json.dumps(report,indent=2));print(report);return passed


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--dt',type=float,default=1e-4);p.add_argument('--duration',type=float,default=.05);a=p.parse_args()
    raise SystemExit(0 if run(a.output,a.dt,a.duration) else 1)
