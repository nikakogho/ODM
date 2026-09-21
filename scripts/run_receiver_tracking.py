"""Fresh exact-state startup with the finite receiver kept in the physical plant."""
import argparse,hashlib,os,sys,unittest
from dataclasses import replace,asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_tracking_policy as control
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend
from scripts import rotating_locked_core as core,artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--design',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    design,_=inputs.parse(a.design.read_bytes());a.output.mkdir(parents=True)
    modules=(inputs,inputs.person_inputs,inputs.receiver,control,control.person,control.cached,control.cached.cache,control.person.drive_control,control.person.drive_control.tracking,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,backend.join,backend.join.legacy,backend.join.legacy.b,core,core.geometry)
    files=[Path(__file__),a.design,*[Path(m.__file__) for m in modules],*[Path('scripts/'+s+'.py') for s in ('test_receiver_tracking_policy','test_receiver_design_inputs','test_compliant_receiver_person')]]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    limits=dict(duration_s=.1,current_A=100.,clutch_Nm=150.,energy_J=1e-6,closure_m=1e-9,tracking_m=.003,spatial_position_m=1e-4,spatial_rotation_rad=1e-4,spatial_speed_m_s=1e-3,spatial_rotation_rate_rad_s=1e-3,temporal_full_state=1e-4)
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),limits=limits,numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},scope='100ms fresh centered vertical startup with identical finite receiver geometry across meshes. Exact-state control; default person/drive preload only. Not stop, brake handover, capture, general-design initialization or physical qualification.')))
    rows=[]
    try:
        evaluate=inputs.receiver.evaluator(backend.evaluator())
        for cells,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            ideal,y,duty,info=fixture.initial(cells)
            free=replace(ideal,drive=replace(ideal.drive,mechanical=replace(ideal.drive.mechanical,fixed_hook=None)))
            selected=replace(design.base,drive=replace(design.base.drive,mechanical=replace(design.base.drive.mechanical,cells=cells)))
            if selected!=free:raise ValueError('This preloader supports only the declared person/drive fixture; other designs need their own initial-condition solve')
            model=replace(design,base=selected);initial=np.r_[y,0.];y=initial.copy();policy=control.build(model,y,info['required_output_torque_Nm'])
            energy=evaluate(model,y,duty)[1]['accounted'];defect=0.;samples=[];peak=[0.];closure=0.;load=0.
            def observed(m,z,*args,**kwargs):
                result=evaluate(m,z,*args,**kwargs);peak[0]=max(peak[0],abs(result[1]['current']));return result
            for index in range(10):
                origin=index*.01
                y,report=core.advance(model,y,.01,mechanical=free.drive.mechanical,evaluate=observed,heat_indices=np.r_[np.arange(free.drive_size-9,free.drive_size),free.size-1,model.size-1],clutch=True,caps=(150.,0.),duty_policy=lambda t,z:control.command(policy,model,origin+t,z)['duty'],maximum_step=.0005,tolerance=tol,method='Radau')
                defect+=report['numerical_defect'];closure=max(closure,report['maximum_accepted_cable_closure_m']);load=max(load,report['maximum_load'][0]);time=(index+1)*.01
                request=control.command(policy,model,time,y);actual=evaluate(model,y,request['duty'])[1];n=free.drive_size;p=free.person.size
                row=dict(time=time,physical=y.tolist(),person_q=y[n:n+p].tolist(),person_v=y[n+p:n+2*p].tolist(),tracking_error=float(y[n+1]-request['reference_height']),energy_error=float(actual['accounted']+defect-energy),receiver_force=actual['receiver_force'],receiver_heat=float(y[-1]),strap_loads=actual['strap_loads'],command=request)
                samples.append(row);print(dict(cells=cells,tolerance=tol,time=time,person_rise=float(y[n+1]-initial[n+1]),tracking_error=row['tracking_error'],current=actual['current']),flush=True)
            result=dict(cells=cells,tolerance=tol,model=asdict(model),policy=asdict(policy),initial=initial.tolist(),samples=samples,maximum_current_A=peak[0],maximum_clutch_Nm=load,maximum_closure_m=closure,numerical_defect=defect)
            rows.append(result);(a.output/f'{cells}-{tol}.json').write_text(artifact_json.dumps(result))
        def difference(key,part):return max(float(np.max(abs(np.array(x[key])[part]-np.array(z[key])[part]))) for x,z in zip(rows[0]['samples'],rows[1]['samples']))
        position=difference('person_q',slice(0,3));rotation=difference('person_q',slice(3,None));speed=difference('person_v',slice(0,3));rate=difference('person_v',slice(3,None))
        temporal=max(float(np.max(abs(np.array(x['physical'])-z['physical']))) for x,z in zip(rows[1]['samples'],rows[2]['samples']))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.'+s for s in ('test_receiver_tracking_policy','test_receiver_design_inputs','test_compliant_receiver_person')]))
        checks=dict(energy=max(abs(s['energy_error']) for r in rows for s in r['samples'])<1e-6,current=max(r['maximum_current_A'] for r in rows)<100.,clutch=max(r['maximum_clutch_Nm'] for r in rows)<150.,closure=max(r['maximum_closure_m'] for r in rows)<1e-9,taut_straps=all(min(s['strap_loads'])>0 for r in rows for s in r['samples']),tracking=max(abs(s['tracking_error']) for r in rows for s in r['samples'])<.003,spatial_position=position<1e-4,spatial_rotation=rotation<1e-4,spatial_speed=speed<1e-3,spatial_rotation_rate=rate<1e-3,temporal=temporal<1e-4,receiver_heat=all(r['samples'][-1]['receiver_heat']>0 for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial_position_m=position,spatial_rotation_rad=rotation,spatial_speed_m_s=speed,spatial_rotation_rate_rad_s=rate,temporal_full_state=temporal,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
