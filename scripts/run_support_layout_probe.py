"""Fresh four-point support probe; no remapping an already moving harness."""
import argparse,hashlib,json,sys
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_tracking_policy as control
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import rotating_locked_core as core,artifact_json,ale_port_checkpoint as checkpoint
from scripts import four_point_support as support

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cells',type=int,choices=(8,16),default=8);p.add_argument('--tolerance',type=float,choices=(1e-7,1e-8),default=1e-7);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    design,_=inputs.parse(a.design.read_bytes());ideal,y,_,info=fixture.initial(a.cells)
    base=replace(ideal,drive=replace(ideal.drive,mechanical=replace(ideal.drive.mechanical,fixed_hook=None)))
    selected=replace(design.base,drive=replace(design.base.drive,mechanical=replace(design.base.drive.mechanical,cells=a.cells)))
    if selected!=base:p.error('Exact supported baseline fixture required')
    baseline=replace(design,base=base);model=support.candidate(baseline);initial=np.r_[y,0.];y=initial.copy()
    policy=control.build(model,y,info['required_output_torque_Nm']);old_policy=control.build(baseline,y,info['required_output_torque_Nm'])
    if policy!=old_policy:p.error('Layout experiment must not change controller coefficients')
    evaluate=inputs.receiver.evaluator(backend.evaluator());first=control.command(policy,model,0.,initial)['duty']
    original=evaluate(baseline,initial,first);candidate=evaluate(model,initial,first)
    if not np.allclose(original[0],candidate[0],rtol=1e-9,atol=1e-9) or abs(original[1]['accounted']-candidate[1]['accounted'])>1e-9:p.error('Supported initial derivative/energy must match baseline')
    a.output.mkdir(parents=True);modules=(inputs,inputs.person_inputs,inputs.receiver,control,control.person,control.cached,control.cached.cache,control.person.drive_control,control.person.drive_control.tracking,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,core,core.geometry,support)
    files=[Path(__file__),a.design,Path('scripts/test_four_point_support.py'),*[Path(m.__file__) for m in modules]]
    hashes={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=hashes,runtime=checkpoint.runtime(),cells=a.cells,tolerance=a.tolerance,horizon_s=1.5,tail_window_s=.1,speed_limit_m_s=.001,model=asdict(model),policy=asdict(policy),scope='Fresh four-point support; same summed strap stiffness/damping and controller coefficients. Assumed massless connectors and geometry. Pilot, not hardware or complete lifecycle qualification.')))
    energy=candidate[1]['accounted'];defect=0.;rows=[];peak=[0.];load=0.;closure=0.;n=model.base.drive_size;b=model.base.person.size
    def observed(m,z,*args,**kwargs):
        dy,row=evaluate(m,z,*args,**kwargs);peak[0]=max(peak[0],abs(row['current']));return dy,row
    try:
        for index in range(75):
            time=index*.02
            y,report=core.advance(model,y,.02,mechanical=model.base.drive.mechanical,evaluate=observed,heat_indices=np.r_[np.arange(n-9,n),model.base.size-1,model.size-1],clutch=True,caps=(150.,0.),duty_policy=lambda t,z:control.command(policy,model,time+t,z)['duty'],maximum_step=.0005,tolerance=a.tolerance,method='Radau')
            defect+=report['numerical_defect'];load=max(load,report['maximum_load'][0]);closure=max(closure,report['maximum_accepted_cable_closure_m']);time+=.02
            request=control.command(policy,model,time,y);actual=evaluate(model,y,request['duty'])[1]
            speeds=dict(person=float(np.linalg.norm(y[n+b:n+b+3])),equipment=float(np.linalg.norm(y[9:12])),terminal=float(np.linalg.norm(y[21:24])),payout=abs(float(y[15])))
            row=dict(time=time,physical=y.tolist(),speeds=speeds,energy_error=float(actual['accounted']+defect-energy),tracking_error=float(y[n+1]-request['reference_height']),strap_loads=actual['strap_loads'],numerical_defect=defect)
            rows.append(row);print(dict(time=time,speeds=speeds),flush=True)
        tail=[r for r in rows if r['time']>=1.4-1e-12]
        checks=dict(sampled_tail_quiet=len(tail)==6 and all(max(r['speeds'].values())<.001 for r in tail),moves=float(y[n+1]-initial[n+1])>1e-4,energy=max(abs(r['energy_error']) for r in rows)<1e-6,current=peak[0]<100.,clutch=load<150.,closure=closure<1e-9,tracking=max(abs(r['tracking_error']) for r in rows)<.003,taut_straps=all(min(r['strap_loads'])>0 for r in rows),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in hashes.items()))
        result=dict(probe_passed=all(checks.values()),checks=checks,cells=a.cells,tolerance=a.tolerance,initial=initial.tolist(),samples=rows,numerical_defect=defect,maximum_current_A=peak[0],maximum_clutch_Nm=load,qualified=False)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(checks,flush=True)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),samples=rows)));raise
