"""Small, continuous spring launch to articulated receiver transfer campaign."""
import argparse,hashlib,json,sys,time
from dataclasses import asdict,replace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scripts import body_capture_join as c,body_drive_join as d,body_winding_join as b,articulated_body as person,body_capture_restart as restart,adaptive_trial
from experiments import variational_environment as e,variational_winding as w
from simulation.src.odm_sim.r30_winding_inputs import reference


def model():
    mm=w.Model(cells=1,ea=100.,dry_mass=40.)
    human=person.Model((person.Segment(-1,40.,(4.,5.,4.)),person.Segment(0,80.,(8.,9.,8.),(0.,-.3,0.),(0.,.3,0.),10.,2.)),gravity=(0.,0.,0.))
    straps=(b.Strap((.2,0.,.1),0,(.1,.1,0.),.3,100.,2.),b.Strap((-.2,0.,-.1),1,(-.1,0.,0.),.8,150.,3.))
    launcher=e.Spring(e.Point('upper',mm.outlet),e.Point('hook'),1.1,1000.,0.,'compression')
    return d.Model(b.Model(mm,human,straps,cable_environment=e.Environment(mm,(launcher,))),d.d.electrical.from_inputs(reference()))


def run(output,dt,case,backend=None,duration=.04,inputs=None):
    from scripts import articulated_model_inputs
    output.mkdir(parents=True);document=None
    if inputs is None:m=model()
    else:m,document=articulated_model_inputs.parse(inputs.read_bytes())
    if backend is not None:m=replace(m,mechanical=replace(m.mechanical,backend=backend))
    start=c.State(c.h.State(d.initial(m)));hook,_=c.hook(m,start)
    target=c.Receiver(center=tuple(map(float,hook+np.array((.002,.1 if case=='miss' else 0.,0.)))),stiffness=1000.,damping=2.,capacity=.5 if case=='failure' else 1000.)
    schedule=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=0.,isolated=False),dict(time=.02,request=-10.,clutch_capacity=1.,brake_capacity=0.,isolated=case=='isolation')]
    source=restart.r.sources();source[__file__]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();warmup=time.perf_counter()
    energy=c.accounted(m,target,start);c.step(m,target,start,dt);warmup=time.perf_counter()-warmup
    state=start;frames=[];clock=time.perf_counter();max_error=0.;statistics=dict(calls=0,rejected=0);steps=0
    def frame():
        s=state.hybrid.drive;row=b.environment(m.mechanical,np.array(s.q),np.array(s.v));x,v=c.hook(m,state)
        return dict(time=s.time,q=s.q,v=s.v,circuit=s.circuit,receiver_load=c.load(m,target,state),strap_loads=row[3],energy_error=c.accounted(m,target,state)-energy,captured=state.anchor is not None,failed=state.failed,hook_speed=float(np.linalg.norm(v)))
    frames.append(frame())
    try:
        while state.hybrid.drive.time<duration-1e-12:
            if time.perf_counter()-clock>300:raise RuntimeError('Declared 300 second case budget exceeded')
            now=state.hybrid.drive.time;command=schedule[0 if now<.02-1e-12 else 1];interval=min(dt,duration-now)
            if now<.02-1e-12:interval=min(interval,.02-now)
            args={k:v for k,v in command.items() if k!='time'}
            state,stats=adaptive_trial.lifecycle_step(lambda s,t:c.step(m,target,s,t,**args),state,float(interval))
            for key in statistics:statistics[key]+=stats[key]
            steps+=1;row=frame();max_error=max(max_error,abs(row['energy_error']))
            if steps%10==0:frames.append(row)
        frames.append(frame());packet=restart.pack(m,target,state,schedule,dt,energy);restored,_,_,_=restart.unpack(m,target,restart.r.common.canonical(packet))
        if restored!=state:raise RuntimeError('Restart mismatch')
        (output/'restart.json').write_text(restart.r.common.canonical(packet));report=dict(completed=True)
    except Exception as error:report=dict(completed=False,error=repr(error))
    current=restart.r.sources();current[__file__]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report['input_document']=document;report['input_document_sha256']=None if document is None else restart.r.common.digest(document)
    report.update(case=case,dt=dt,duration=duration,model=asdict(m),receiver=asdict(target),schedule=schedule,final_state=asdict(state),energy_reference=energy,max_energy_error=max_error,events=state.events,steps=steps,statistics=statistics,warmup_seconds=warmup,elapsed=time.perf_counter()-clock,sources=source,sources_unchanged=source==current,scope='Bounded one-cell EA100 N, zero gravity, synthetic 120 kg articulated body, spring launch, ideal receiver; not full-duty retrieval or validation')
    (output/'summary.json').write_text(json.dumps(report,indent=2));(output/'frames.json').write_text(json.dumps(frames));print({k:report[k] for k in ('case','dt','completed','max_energy_error','events','elapsed','sources_unchanged')},flush=True)
    if not report['completed'] or not report['sources_unchanged']:raise RuntimeError(report.get('error','Source change'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=('capture','miss','failure','isolation'),default='capture');p.add_argument('--dt',type=float,default=1e-4);p.add_argument('--backend',choices=('reference','compiled'));p.add_argument('--duration',type=float,default=.04);p.add_argument('--inputs',type=Path);a=p.parse_args()
    if a.output.exists() or not 0<a.dt<=1e-4 or not .04<=a.duration<=1.:p.error('Fresh output, dt in (0, 1e-4] and duration in [0.04, 1] required')
    run(a.output,a.dt,a.case,a.backend,a.duration,a.inputs)
