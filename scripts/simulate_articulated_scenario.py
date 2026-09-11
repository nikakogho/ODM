"""Run an explicit parameter/pose/receiver/command document, preserving evidence."""
import argparse,hashlib,json,sys,time
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scripts import articulated_scenario_inputs as inputs,body_capture_join as capture,body_capture_restart as restart,body_winding_join as body,adaptive_trial


def sources():
    result=restart.r.sources()
    for name in ('articulated_scenario_inputs.py','simulate_articulated_scenario.py','adaptive_trial.py'):
        path=Path('scripts')/name;result[path.as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def run(path,output,budget):
    raw=path.read_bytes();model,receiver,state,doc=inputs.parse(raw);output.mkdir(parents=True);manifest=sources();started=time.perf_counter();energy=capture.accounted(model,receiver,state);frames=[];steps=0;index=0;max_error=0.;schedule=doc['commands']
    def frame():
        s=state.hybrid.drive;row=body.environment(model.mechanical,np.array(s.q),np.array(s.v))
        return dict(time=s.time,q=s.q,v=s.v,circuit=s.circuit,strap_loads=row[3],receiver_load=capture.load(model,receiver,state),captured=state.anchor is not None,failed=state.failed,energy_error=capture.accounted(model,receiver,state)-energy)
    frames.append(frame())
    try:
        while state.hybrid.drive.time<doc['duration']-1e-12:
            if time.perf_counter()-started>budget:raise RuntimeError('Declared scenario budget exceeded')
            now=state.hybrid.drive.time
            while index+1<len(schedule) and now>=schedule[index+1]['time']-64*np.finfo(float).eps*max(1.,abs(now)):index+=1
            dt=min(doc['outer_dt'],doc['duration']-now)
            if index+1<len(schedule):dt=min(dt,schedule[index+1]['time']-now)
            command={key:value for key,value in schedule[index].items() if key!='time'}
            state,_=adaptive_trial.lifecycle_step(lambda s,t:capture.step(model,receiver,s,t,**command),state,float(dt));steps+=1;row=frame();max_error=max(max_error,abs(row['energy_error']))
            if steps%10==0:frames.append(row)
        packet=restart.pack(model,receiver,state,schedule,doc['outer_dt'],energy);(output/'restart.json').write_text(restart.r.common.canonical(packet));report=dict(completed=True)
    except Exception as error:report=dict(completed=False,error=repr(error))
    frames.append(frame());report.update(input_document=doc,input_sha256=hashlib.sha256(raw).hexdigest(),sources=manifest,sources_unchanged=manifest==sources(),final_state=asdict(state),energy_reference=energy,max_energy_error=max_error,steps=steps,elapsed=time.perf_counter()-started,command_index=index,budget_seconds=budget,scope='User-configurable bounded articulated simulation; completion is not task success, convergence or physical validation')
    (output/'summary.json').write_text(json.dumps(report,indent=2));(output/'frames.json').write_text(json.dumps(frames));print({key:report[key] for key in ('completed','sources_unchanged','max_energy_error','steps','elapsed')})
    if not report['completed'] or not report['sources_unchanged']:raise RuntimeError(report.get('error','Source changed'))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scenario',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--budget',type=float,default=300.);a=p.parse_args()
    if a.output.exists() or not 0<a.budget<=3600:p.error('Fresh output and bounded budget required')
    run(a.scenario,a.output,a.budget)
