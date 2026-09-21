"""Source-frozen supported articulated-person tracking campaign."""
import argparse,hashlib,os,sys,time,unittest
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import person_tracking_policy as control,supported_carrier_person as fixture
from scripts import carrier_person_backend as backend,rotating_locked_core as core,artifact_json,ale_port_checkpoint as checkpoint
from scripts import cached_person_command as cached


def case(n,tolerance,duration,evaluate,reference_cache=False):
    m,y,duty,info=fixture.initial(n);policy=control.build(m,y,info['required_output_torque_Nm'])
    initial=y.copy();energy=evaluate(m,y,duty)[1]['accounted'];defect=0.;rows=[];samples=[y.tolist()]
    limits=dict(current=0.,strap_max=0.,strap_min=float('inf'),closure=0.)
    def observe(model,state,*args,**kwargs):
        result=evaluate(model,state,*args,**kwargs);row=result[1]
        limits['current']=max(limits['current'],abs(row['current']))
        limits['strap_max']=max(limits['strap_max'],max(row['strap_loads']))
        limits['strap_min']=min(limits['strap_min'],min(row['strap_loads']))
        return result
    heats=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1]
    command_function=cached.command if reference_cache else control.command
    for i in range(round(duration/.025)):
        origin=i*.025
        def command(t,state):return command_function(policy,m,origin+t,state)['duty']
        y,report=core.advance(m,y,.025,mechanical=m.drive.mechanical,evaluate=observe,heat_indices=heats,clutch=True,caps=(150.,0.),
            duty_policy=command,method='Radau',maximum_step=.001,tolerance=tolerance)
        limits['closure']=max(limits['closure'],report['maximum_accepted_cable_closure_m'])
        defect+=report['numerical_defect'];now=(i+1)*.025;request=command_function(policy,m,now,y)
        physical=evaluate(m,y,request['duty'])[1]
        row=dict(time=now,person_height=float(y[m.drive_size+1]),person_rise=float(y[m.drive_size+1]-initial[m.drive_size+1]),
            person_speed=float(y[m.drive_size+m.person.size+1]),carrier_height=float(y[1]),carrier_speed=float(y[10]),payout_speed=float(y[15]),
            current=float(physical['current']),strap_loads=physical['strap_loads'],person_q=y[m.drive_size:m.drive_size+m.person.size].tolist(),
            command=request,energy_error=float(physical['accounted']+defect-energy),report=report)
        rows.append(row);samples.append(y.tolist());print(dict(cells=n,tolerance=tolerance,**{k:v for k,v in row.items() if k not in ('report','person_q')}),flush=True)
    return dict(cells=n,tolerance=tolerance,duration=duration,policy=asdict(policy),initial_info=info,rows=rows,samples=samples,maximum=limits)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=.1);p.add_argument('--reference-cache',action='store_true');p.add_argument('--compare-samples',type=Path);a=p.parse_args()
    if a.output.exists() or a.duration not in (.1,.7):p.error('Fresh output and declared 0.1 or 0.7 s horizon required')
    a.output.mkdir(parents=True)
    j=backend.join;l=j.legacy
    modules=(control,control.drive_control,control.drive_control.tracking,fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,core,core.geometry,cached,cached.cache,j,l,l.b,l.contact,l.routing,l.joint)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],*[Path('scripts/'+name+'.py') for name in ('test_person_tracking_policy','test_cached_person_command','test_cached_tracking_reference','test_rotating_locked_core','test_cable_geometry_monitor')]]
    if a.compare_samples:files.extend(a.compare_samples/f'{n}-{tol}.json' for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)))
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),duration=a.duration,reference_cache=a.reference_cache,compare_samples=str(a.compare_samples) if a.compare_samples else None,
        numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},
        limits=dict(energy=1e-6,mesh_person_position=1e-4,mesh_person_speed=1e-3,mesh_current=.05,temporal_full_state=1e-4,current=100.,clutch=150.,tracking_error=.003,final_speed=.001,closure=1e-9),
        scope='Ideal fixed anchor, centered carrier, 120kg two-segment person, 40kg dry carrier, explicit compliant straps; exact continuous root-position feedback. No sensor/actuator/fall-arrest or tissue qualification.')))
    cases=[]
    try:
        evaluate=backend.evaluator();m,y,duty,_=fixture.initial(8);start=time.perf_counter();evaluate(m,y,duty);warmup=time.perf_counter()-start
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            row=case(n,tol,a.duration,evaluate,a.reference_cache);cases.append(row);(a.output/f'{n}-{tol}.json').write_text(artifact_json.dumps(row))
        paired=list(zip(cases[0]['rows'],cases[1]['rows']))
        position=max(abs(x['person_height']-y['person_height']) for x,y in paired)
        speed=max(abs(x['person_speed']-y['person_speed']) for x,y in paired)
        current=max(abs(x['current']-y['current']) for x,y in paired)
        temporal=max(float(np.max(abs(np.array(x)-y))) for x,y in zip(cases[1]['samples'],cases[2]['samples']))
        tracking=max(abs(r['person_height']-r['command']['reference_height']) for c in cases for r in c['rows'])
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.'+name for name in ('test_person_tracking_policy','test_cached_person_command','test_cached_tracking_reference','test_rotating_locked_core','test_cable_geometry_monitor')]))
        checks=dict(energy=max(abs(r['energy_error']) for c in cases for r in c['rows'])<1e-6,mesh_position=position<1e-4,mesh_speed=speed<1e-3,mesh_current=current<.05,temporal=temporal<1e-4,
            current=max(c['maximum']['current'] for c in cases)<100.,clutch=max(r['report']['maximum_load'][0] for c in cases for r in c['rows'])<150.,
            closure=max(c['maximum']['closure'] for c in cases)<1e-9,taut_straps=min(c['maximum']['strap_min'] for c in cases)>0.,tracking=tracking<.003,
            moves=all(c['rows'][-1]['person_rise']>1e-4 for c in cases),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        if a.duration==.7:
            checks['stopped']=all(max(abs(c['rows'][-1][k]) for k in ('person_speed','carrier_speed','payout_speed'))<.001 for c in cases)
        if a.compare_samples:
            import json
            references=[json.loads((a.compare_samples/f'{c["cells"]}-{c["tolerance"]}.json').read_text()) for c in cases]
            checks['exact_saved_sample_parity']=all(c['duration']==r['duration'] and np.array_equal(np.array(c['samples']),np.array(r['samples'])) for c,r in zip(cases,references))
        result=dict(passed=all(checks.values()),checks=checks,position_error=position,speed_error=speed,current_error=current,temporal=temporal,maximum_tracking_error=tracking,stopping_assessed=a.duration==.7,warmup_s=warmup,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(cases))));raise
