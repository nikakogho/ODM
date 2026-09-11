"""Short continuous dual spring launch/capture/current-command campaign."""
import argparse,json,time,sys,hashlib
from dataclasses import asdict,replace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scripts import dual_receiver as c,dual_receiver_restart as restart,twin_winding as twin,twin_environment as te,two_drive_circuit as drive
from experiments import variational_winding as w,variational_environment as e
from simulation.src.odm_sim.r30_winding_inputs import reference


def fixture(case):
    mm=twin.Model(w.Model(cells=1,dry_mass=40.,person_mass=120.,person_position=(0.,-.5,0.),ea=100.));electrical=drive.electrical.from_inputs(reference());lines=[]
    for i in (0,1):lines.append(e.Environment(mm.component(i),(e.Spring(e.Point('upper',mm.outlets[i]),e.Point('hook'),1.1,1000.,0.,'compression'),)))
    springs=[e.Spring(e.Point('upper',(x,0.,z)),e.Point('person',(x,0.,z)),.5,10000.,100.,'tension') for x,z in ((-.1,-.1),(-.1,.1),(.1,-.1),(.1,.1))];springs.append(e.Spring(e.Point('world',(0.,-.5,0.)),e.Point('person'),0.,10000.,100.))
    m=drive.Model(mm,(electrical,electrical),te.Environment(mm,tuple(lines),tuple(springs)));s=c.State(c.h.State(drive.initial(m)));receivers=[]
    for i in (0,1):
        x,_=c.hook(m,s,i);center=x+np.array((.002 if i==0 else .006,1. if case=='miss-second' and i==1 else 0.,0.));receivers.append(c.Receiver(center=tuple(map(float,center)),stiffness=1000.,damping=2.,capacity=.5 if case=='weak-second' and i==1 else 1000.))
    return m,tuple(receivers),s


def run(a):
    def sources():return {**restart.nested.sources(),**restart.sources(),str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    manifest=sources();m,receivers,s=fixture(a.case);energy=c.accounted(m,receivers,s);start=time.perf_counter();count=0;error=0.;frames=[];a.output.mkdir(parents=True)
    commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[0.,0.],brake_capacities=[0.,0.],isolated=False),dict(time=.02,requests=[-10.,-20.],clutch_capacities=[1.,1.],brake_capacities=[0.,0.],isolated=a.case=='isolation')]
    def frame():return dict(time=s.hybrid.drive.time,q=s.hybrid.drive.q,v=s.hybrid.drive.v,circuit=s.hybrid.drive.circuit,receiver_loads=[c.load(m,r,s,i) for i,r in enumerate(receivers)],captured=[a.anchor is not None for a in s.attachments],failed=[a.failed for a in s.attachments],energy_error=c.accounted(m,receivers,s)-energy)
    frames.append(frame())
    try:
        while s.hybrid.drive.time<a.duration-1e-12:
            if time.perf_counter()-start>a.budget:raise RuntimeError('Declared dual launch runtime budget')
            now=s.hybrid.drive.time;command=commands[1 if now>=.02-1e-12 else 0];dt=min(a.dt,a.duration-now,.02-now if now<.02-1e-12 else a.dt);s=c.step(m,receivers,s,dt,**{key:value for key,value in command.items() if key!='time'});count+=1;row=frame();error=max(error,abs(row['energy_error']));frames.append(row)
        packet=restart.pack(m,receivers,s,commands,a.dt,energy);(a.output/'restart.json').write_text(restart.nested.common.canonical(packet));report=dict(completed_horizon=True)
    except Exception as failure:report=dict(completed_horizon=False,error=repr(failure))
    report.update(model=asdict(m),receivers=[asdict(r) for r in receivers],final_state=asdict(s),energy_reference=energy,max_energy_error=error,case=a.case,duration=a.duration,outer_dt=a.dt,commands=commands,steps=count,elapsed=time.perf_counter()-start,source_manifest=manifest,sources_unchanged=manifest==sources(),scope='Continuous 40 ms zero-gravity soft-cable rigid-person twin fixture; not full useful retrieval')
    (a.output/('summary.json' if report['completed_horizon'] else 'failure.json')).write_text(json.dumps(report,indent=2));(a.output/'frames.json').write_text(json.dumps(frames));print({k:report[k] for k in ('completed_horizon','sources_unchanged','max_energy_error','steps','elapsed')});print([a.events for a in s.attachments])
    if not report['completed_horizon'] or not report['sources_unchanged']:raise RuntimeError(report.get('error','Sources changed'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=('capture','miss-second','weak-second','isolation'),default='capture');p.add_argument('--dt',type=float,default=.0001);p.add_argument('--duration',type=float,default=.04);p.add_argument('--budget',type=float,default=300.);a=p.parse_args()
    if a.output.exists() or not 0<a.dt<=.0001 or not .02<a.duration<=.2 or not 0<a.budget<=900:p.error('Fresh output and bounded campaign inputs')
    run(a)
