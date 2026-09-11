"""Bounded full-stiffness gravity hold/release; not a launch lifecycle."""
import argparse,json,time,sys,hashlib
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scripts import supported_weight_fixture as fixture,implicit_hybrid_candidate as solver
from scripts.run_implicit_lifecycle_candidate import sources as core_sources


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--capacity',type=float,required=True);p.add_argument('--duration',type=float,default=.02);p.add_argument('--dt',type=float,default=.0001);p.add_argument('--budget',type=float,default=300.);a=p.parse_args()
    if a.output.exists() or not 0<=a.capacity<=100 or not 0<a.duration<=.1 or not 0<a.dt<=.0001 or not 0<a.budget<=900:p.error('Fresh output and bounded inputs')
    def sources():return {**core_sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path('scripts/supported_weight_fixture.py'))}}
    manifest=sources();m,env,start,expected=fixture.fixture(2);s=solver.State(start);energy=solver.accounted(m,s)+env.potential(s.drive.q);began=time.perf_counter();frames=[];error=0.;count=0;a.output.mkdir(parents=True)
    def frame():return dict(time=s.drive.time,q=s.drive.q,v=s.drive.v,circuit=s.drive.circuit,modes=s.modes,brake_heat=s.drive.brake_heat,energy_error=solver.accounted(m,s)+env.potential(s.drive.q)-energy)
    frames.append(frame())
    try:
        while s.drive.time<a.duration-1e-12:
            if time.perf_counter()-began>a.budget:raise RuntimeError('Declared supported release runtime budget')
            s=solver.step(m,s,min(a.dt,a.duration-s.drive.time),brake_capacity=a.capacity,environment=env,tolerance=1e-9);count+=1;row=frame();error=max(error,abs(row['energy_error']));frames.append(row)
        report=dict(completed_horizon=True)
    except Exception as failure:report=dict(completed_horizon=False,error=repr(failure))
    report.update(model=asdict(m),environment=asdict(env),initial_state=asdict(solver.State(start)),final_state=asdict(s),source_manifest=manifest,sources_unchanged=manifest==sources(),expected_static=expected,energy_reference=energy,max_energy_error=error,steps=count,elapsed=time.perf_counter()-began,capacity=a.capacity,outer_dt=a.dt,duration=a.duration,scope=__doc__)
    (a.output/('summary.json' if report['completed_horizon'] else 'failure.json')).write_text(json.dumps(report,indent=2));(a.output/'frames.json').write_text(json.dumps(frames));print({k:report[k] for k in ('completed_horizon','sources_unchanged','max_energy_error','steps','elapsed')});print('brake_heat',s.drive.brake_heat,'payout_delta',s.drive.q[6]-start.q[6])
    if not report['completed_horizon'] or not report['sources_unchanged']:raise RuntimeError(report.get('error','Sources changed'))


if __name__=='__main__':main()
