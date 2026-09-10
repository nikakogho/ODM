"""Bounded free chassis/person strap fixture; not a supported ascent."""
import argparse
from dataclasses import asdict
import hashlib,json,time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference


def sources():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('experiments').glob('*.py')}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--duration',type=float,default=.2);parser.add_argument('--dt',type=float,default=.0001)
    a=parser.parse_args()
    if a.output.exists():parser.error('Refusing overwrite')
    if not 0<a.duration<=1 or not 0<a.dt<=.0001:parser.error('Bounded duration and step required')
    a.output.mkdir(parents=True);manifest=sources();started=time.perf_counter()
    m=d.Model(w.Model(dry_mass=40.,person_mass=120.,ea=100.,outlet=(0.,.2,.1),person_position=(.05,-.3,.15)),d.electrical.from_inputs(reference()),'compiled')
    env=e.Environment(m.mechanical,tuple(e.Spring(e.Point('upper',(x,y,0.)),e.Point('person',(x,y,0.)),.25,1000.,10.,'tension') for x,y in ((-.15,.2),(.15,.2),(-.15,-.2),(.15,-.2))))
    s=h.State(d.initial(m));initial=h.accounted(m,s)+env.potential(s.drive.q);before=w.evaluate(m.mechanical,s.drive.q,s.drive.v)
    frames=[];max_energy=0.;count=int(round(a.duration/a.dt))
    if abs(count*a.dt-a.duration)>1e-12:parser.error('Whole number of steps required')
    def frame():
        return dict(time=s.drive.time,q=s.drive.q,v=s.drive.v,heat=s.drive.environment_heat,energy_error=h.accounted(m,s)+env.potential(s.drive.q)-initial)
    frames.append(frame())
    try:
        for i in range(count):
            if time.perf_counter()-started>600:raise RuntimeError('600 second fixture budget exceeded')
            s=h.step(m,s,a.dt,environment=env,clutch_capacity=100.,brake_capacity=100.)
            max_energy=max(max_energy,abs(h.accounted(m,s)+env.potential(s.drive.q)-initial))
            if (i+1)%max(1,round(.005/a.dt))==0:frames.append(frame())
            if (i+1)%1000==0:print(dict(step=i+1,time=s.drive.time,elapsed=time.perf_counter()-started),flush=True)
        after=w.evaluate(m.mechanical,s.drive.q,s.drive.v)
        errors={key:float(np.max(abs(after[key]-before[key]))) for key in ('momentum','angular_momentum')}
        passed=max_energy<1e-5 and max(errors.values())<1e-7 and abs(s.projection_work)<1e-8 and sources()==manifest
        report=dict(passed=passed,scope='free two-body strap fixture; no gravity, capture, anatomical contact or ascent',steps=count,dt=a.dt,duration=a.duration,max_energy_error=max_energy,projection_work=s.projection_work,errors=errors,elapsed=time.perf_counter()-started,source_manifest=manifest,model=asdict(m),environment=asdict(env),final_state=asdict(s))
        (a.output/'summary.json').write_text(json.dumps(report,indent=2));(a.output/'frames.json').write_text(json.dumps(frames))
        print({k:v for k,v in report.items() if k not in ('source_manifest','model','environment','final_state')})
        return 0 if passed else 1
    except Exception as error:
        (a.output/'failure.json').write_text(json.dumps(dict(error=repr(error),time=s.drive.time,elapsed=time.perf_counter()-started,source_manifest=manifest,final_state=asdict(s)),indent=2));raise


if __name__=='__main__':raise SystemExit(main())
