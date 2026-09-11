"""Bounded full-weight articulated dual brake release/hold investigation."""
import argparse,json,time,sys,hashlib
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import supported_articulated_dual as fixture,twin_articulated_restart as restart


def sources():
    files=(Path(__file__),Path(fixture.__file__))
    return {**restart.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}


def run(a):
    m,start,reference=fixture.fixture();s=restart.h.State(start);energy=restart.h.accounted(m,s);manifest=sources();began=time.perf_counter();steps=0;maximum=0.;frames=[];a.output.mkdir(parents=True)
    def frame():return dict(time=s.drive.time,q=s.drive.q,v=s.drive.v,friction_heat=s.drive.friction_heat,energy_error=restart.h.accounted(m,s)-energy,modes=s.modes)
    frames.append(frame())
    commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[0.,0.],brake_capacities=[a.first_brake,50.],isolated=False)]
    try:
        while s.drive.time<a.duration-1e-14:
            if time.perf_counter()-began>a.budget:raise RuntimeError('Declared full-weight release runtime budget')
            dt=min(a.dt,a.duration-s.drive.time);s=restart.h.step(m,s,float(dt),brake_capacities=(a.first_brake,50.));steps+=1;maximum=max(maximum,abs(restart.h.accounted(m,s)-energy))
            if steps%10==0:frames.append(frame())
            if steps%200==0:print(dict(steps=steps,time=s.drive.time,elapsed=time.perf_counter()-began,energy_error=maximum),flush=True)
        report=dict(completed_horizon=True)
    except Exception as error:report=dict(completed_horizon=False,error=repr(error))
    frames.append(frame());report.update(source_manifest=manifest,sources_unchanged=manifest==sources(),model=asdict(m),initial_state=asdict(start),final_state=asdict(s),reference=reference,energy_reference=energy,max_energy_error=maximum,dt=a.dt,duration=a.duration,commands=commands,steps=steps,elapsed=time.perf_counter()-began,scope='Full-weight short brake release from analytic equilibrium; fixed compliant world anchors, no launcher or retrieval duty')
    (a.output/('summary.json' if report['completed_horizon'] else 'failure.json')).write_text(json.dumps(report,indent=2));(a.output/'frames.json').write_text(json.dumps(frames))
    if report['sources_unchanged']:
        packet=restart.pack(m,s,commands,a.dt,energy);(a.output/'restart.json').write_text(restart.common.canonical(packet))
    print({k:report[k] for k in ('completed_horizon','sources_unchanged','max_energy_error','steps','elapsed')})
    if not report['completed_horizon'] or not report['sources_unchanged']:raise RuntimeError(report.get('error','Sources changed'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--dt',type=float,default=1e-6);p.add_argument('--duration',type=float,default=.002);p.add_argument('--first-brake',type=float,default=10.);p.add_argument('--budget',type=float,default=600.);a=p.parse_args()
    if a.output.exists() or not 0<a.dt<=1e-6 or not 0<a.duration<=.02 or a.first_brake not in (10.,50.) or not 0<a.budget<=1800:p.error('Fresh output and bounded provisional fixture')
    run(a)
