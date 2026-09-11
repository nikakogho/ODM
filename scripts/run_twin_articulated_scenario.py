"""Source-bound runner for editable articulated dual scenarios."""
import argparse,json,time,hashlib,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import twin_articulated_inputs as inputs


def sources():
    files=(Path(__file__),Path(inputs.__file__))
    return {**inputs.restart.nested.sources(),**inputs.restart.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}


def run(path,output,budget):
    raw=path.read_bytes();m,receivers,state,doc=inputs.parse(raw);c=inputs.c;manifest=sources();energy=c.accounted(m,receivers,state);began=time.perf_counter();count=0;maximum=0.;frames=[];output.mkdir(parents=True)
    def frame():return dict(time=state.hybrid.drive.time,q=state.hybrid.drive.q,v=state.hybrid.drive.v,circuit=state.hybrid.drive.circuit,attachments=[asdict(a) for a in state.attachments],energy_error=c.accounted(m,receivers,state)-energy)
    frames.append(frame());command_index=0;next_frame=.001
    try:
        while state.hybrid.drive.time<doc['duration']-1e-12:
            if time.perf_counter()-began>budget:raise RuntimeError('Declared articulated dual runtime budget')
            now=state.hybrid.drive.time
            while command_index+1<len(doc['commands']) and doc['commands'][command_index+1]['time']<=now:command_index+=1
            command={k:v for k,v in doc['commands'][command_index].items() if k!='time'}
            boundary=doc['commands'][command_index+1]['time'] if command_index+1<len(doc['commands']) else doc['duration']
            mm=m.mechanical.cable;dt=min(doc['dt'],doc['duration']-now,boundary-now)
            for line in (0,1):
                model=mm.component(line);index=mm.indices(line);length=state.hybrid.drive.q[index[6]];speed=abs(state.hybrid.drive.v[index[6]])
                dt=min(dt,.04*length/model.cells/(np.sqrt(model.ea/model.density)+speed))
            state=c.step(m,receivers,state,float(dt),**command);count+=1;maximum=max(maximum,abs(c.accounted(m,receivers,state)-energy))
            if state.hybrid.drive.time>=next_frame:frames.append(frame());next_frame+=.001
            if count%100==0:print(dict(steps=count,time=state.hybrid.drive.time,elapsed=time.perf_counter()-began),flush=True)
        report=dict(completed_horizon=True)
    except Exception as error:report=dict(completed_horizon=False,error=repr(error))
    frames.append(frame());report.update(source_manifest=manifest,sources_unchanged=manifest==sources(),input_document=doc,input_sha256=hashlib.sha256(raw).hexdigest(),final_state=asdict(state),energy_reference=energy,max_energy_error=maximum,steps=count,elapsed=time.perf_counter()-began,scope='Provisional articulated dual ideal-receiver scenario; no empirical validation')
    (output/('summary.json' if report['completed_horizon'] else 'failure.json')).write_text(json.dumps(report,indent=2));(output/'frames.json').write_text(json.dumps(frames))
    packet=inputs.restart.pack(m,receivers,state,doc['commands'],doc['dt'],energy);(output/'restart.json').write_text(inputs.common.canonical(packet))
    print({k:report[k] for k in ('completed_horizon','sources_unchanged','max_energy_error','steps','elapsed')})
    if not report['completed_horizon'] or not report['sources_unchanged']:raise RuntimeError(report.get('error','Sources changed'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--budget',type=float,default=600.);a=p.parse_args()
    if a.output.exists() or not 0<a.budget<=3600:p.error('Fresh output and bounded runtime')
    run(a.input,a.output,a.budget)
