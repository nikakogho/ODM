"""Exploratory unchanged-controller continuation; never retroactively passes 0.7 s."""
import argparse,hashlib,json,sys
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_tracking_policy as control
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import rotating_locked_core as core,artifact_json,ale_port_checkpoint as checkpoint

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--parent',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    parent=json.loads(a.parent.read_text());cells=parent['cells'];tol=parent['tolerance']
    if parent['duration']!=.7 or len(parent['samples'])!=70:p.error('Completed 0.7 second case required')
    model,_=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=cells))))
    _,initial,_,info=fixture.initial(cells);initial=np.r_[initial,0.];policy=control.build(model,initial,info['required_output_torque_Nm'])
    if json.loads(artifact_json.dumps(asdict(model)))!=parent['model'] or json.loads(artifact_json.dumps(asdict(policy)))!=parent['policy'] or not np.array_equal(initial,parent['initial']):p.error('Identical physical model, controller and initial reference required')
    y=np.array(parent['samples'][-1]['physical']);defect=parent['numerical_defect'];rows=[]
    if abs(parent['samples'][-1]['time']-.7)>1e-12:p.error('Exact global continuation time required')
    a.output.mkdir(parents=True)
    modules=(inputs,inputs.person_inputs,inputs.receiver,control,control.person,control.cached,control.cached.cache,control.person.drive_control,control.person.drive_control.tracking,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,core,core.geometry)
    files=[Path(__file__),a.design,a.parent,*[Path(m.__file__) for m in modules]]
    hashes={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=hashes,parent=str(a.parent.resolve()),runtime=checkpoint.runtime(),horizon_s=1.5,sample_interval_s=.02,tail_window_s=.1,speed_limit_m_s=.001,scope='Exploratory extended-settling probe with unchanged model/controller; earlier 0.7s stop remains failed. Sampled tail only, not continuous dwell certification.')))
    evaluate=inputs.receiver.evaluator(backend.evaluator());energy=evaluate(model,initial,control.command(policy,model,0.,initial)['duty'])[1]['accounted'];peak=[0.];maximum_load=0.;closure=0.
    def observed(m,z,*args,**kwargs):
        dy,row=evaluate(m,z,*args,**kwargs);peak[0]=max(peak[0],abs(row['current']));return dy,row
    n=model.base.drive_size;b=model.base.person.size
    try:
        for index in range(40):
            time=.7+index*.02
            y,report=core.advance(model,y,.02,mechanical=model.base.drive.mechanical,evaluate=observed,heat_indices=np.r_[np.arange(n-9,n),model.base.size-1,model.size-1],clutch=True,caps=(150.,0.),duty_policy=lambda t,z:control.command(policy,model,time+t,z)['duty'],maximum_step=.0005,tolerance=tol,method='Radau')
            defect+=report['numerical_defect'];maximum_load=max(maximum_load,report['maximum_load'][0]);closure=max(closure,report['maximum_accepted_cable_closure_m']);time+=.02
            request=control.command(policy,model,time,y);actual=evaluate(model,y,request['duty'])[1]
            speeds=dict(person=float(np.linalg.norm(y[n+b:n+b+3])),equipment=float(np.linalg.norm(y[9:12])),terminal=float(np.linalg.norm(y[21:24])),payout=abs(float(y[15])))
            row=dict(time=time,physical=y.tolist(),speeds=speeds,energy_error=float(actual['accounted']+defect-energy),tracking_error=float(y[n+1]-request['reference_height']),strap_loads=actual['strap_loads'])
            rows.append(row);print(dict(time=time,speeds=speeds),flush=True)
        tail=[r for r in rows if r['time']>=1.4-1e-12]
        checks=dict(sampled_tail_quiet=len(tail)==6 and all(max(r['speeds'].values())<.001 for r in tail),energy=max(abs(r['energy_error']) for r in rows)<1e-6,current=peak[0]<100.,clutch=maximum_load<150.,closure=closure<1e-9,tracking=max(abs(r['tracking_error']) for r in rows)<.003,taut_straps=all(min(r['strap_loads'])>0 for r in rows),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in hashes.items()))
        result=dict(probe_passed=all(checks.values()),checks=checks,cells=cells,tolerance=tol,initial=parent['samples'][-1]['physical'],initial_defect=parent['numerical_defect'],numerical_defect=defect,samples=rows,maximum_current_A=peak[0],maximum_clutch_Nm=maximum_load,maximum_closure_m=closure,qualified=False)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(checks,flush=True)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),samples=rows)));raise
