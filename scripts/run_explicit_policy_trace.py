"""Accumulated opt-in policy comparison over the original 50 ms transient."""
import argparse,hashlib,json,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_initial_state as initial,carrier_person_backend as backend
from scripts import person_event_continuation as motion,explicit_interval_observer as observe,finite_transfer_metrics as metrics,artifact_json
from scripts.run_selected_regression import sources


def validate_reference(model,manifest,summary,case):
    if summary.get('passed') is not True or manifest['model']!=artifact_json.normalize(asdict(model)) or manifest['observation_interval_s']!=.005 or manifest['steps']!=10:
        raise ValueError('Passing exact-model 50 ms reference required')
    if case['tolerance']!=1e-8 or case['maximum_step_s']!=.00005 or case['split']!=1 or len(case['samples'])!=11:
        raise ValueError('Exact complete reference policy required')
    for i,row in enumerate(case['samples']):
        if row['events'] or type(row['time']) not in (int,float) or not np.isfinite(row['time']) or abs(row['time']-i*.005)>1e-12:raise ValueError('Original event-free observation clock required')
    first=case['samples'][0]
    if first['modes'] is not None or first['numerical_defect']!=0 or first['projection_work']!=0:
        raise ValueError('Fresh unmodified physical reference start required')


def run(design,reference,output):
    if output.exists():raise ValueError('Fresh output required')
    paths=[design,*[reference/name for name in ('manifest.json','summary.json','1e-08.json')]]
    def snapshot():return {**sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    before=snapshot();model,_=inputs.parse(design.read_bytes());manifest=json.loads(paths[1].read_text())
    parent=json.loads(paths[2].read_text());case=json.loads(paths[3].read_text());validate_reference(model,manifest,parent,case)
    cmd=manifest['command'];mechanical=model.base.drive.mechanical;d=model.base.drive_size
    heat=np.r_[np.arange(d-9,d),model.size-2,model.size-1];evaluate=initial.receiver.evaluator(backend.evaluator())
    first=case['samples'][0];initial.describe(model,first['physical']);output.mkdir(parents=True)
    switches={k:cmd[k] for k in ('connected','isolated','dump')};duty=float(cmd['duty']);caps=tuple(map(float,cmd['capacities_Nm']))
    start=time.perf_counter();modes=observe.phase.phase.select(model,first['physical'],duty,caps,mechanical=mechanical,base=evaluate,**switches)
    warmup=time.perf_counter()-start
    states={name:motion.State(tuple(first['physical']),modes=modes) for name in ('reference','candidate')}
    totals={name:0. for name in states};records=[]
    try:
        for index in range(10):
            results={};saved={}
            for name in (('reference','candidate') if index%2==0 else ('candidate','reference')):
                tolerance,step=(1e-8,.00005) if name=='reference' else (1e-7,.0002)
                advance,trace=observe.observer(model,states[name]);start=time.perf_counter()
                final,report=advance(model,states[name],.005,mechanical=mechanical,base=evaluate,heat_indices=heat,friction_heat_indices=(d-2,d-1),
                    duty_policy=lambda t,z:duty,capacity_policy=lambda t,z:caps,**switches,
                    maximum_step=step,tolerance=tolerance,method='Radau',record_intervals=True)
                elapsed=time.perf_counter()-start;totals[name]+=elapsed;times,physical=trace()
                results[name]=(final,report,times,physical)
                saved[name]=dict(elapsed_s=elapsed,state=asdict(final),report=report,accepted_times_s=times.tolist())
                states[name]=final  # Own continuation; never copy the reference into the candidate.
            union=np.unique(np.r_[results['reference'][2],results['candidate'][2]])
            errors={key:0. for key in metrics.LIMITS};torque_error=0.;dense_closure=0.
            for t in union:
                pair={name:r[3](float(t)) for name,r in results.items()}
                err=metrics.compare_temporal_states(mechanical,pair['reference'],pair['candidate'])
                errors={k:max(v,err[k]) for k,v in errors.items()};forces={}
                for name,y in pair.items():
                    _,row=observe.phase.phase.evaluate(model,y,duty,caps,mechanical=mechanical,base=evaluate,friction_heat_indices=(d-2,d-1),modes=modes,probe=True,**switches)
                    forces[name]=row['port_forces'];dense_closure=max(dense_closure,float(max(abs(row['closure']))))
                torque_error=max(torque_error,float(max(abs(forces['reference']-forces['candidate']))))
            heat_error=float(max(abs(np.array(states['reference'].physical)[heat]-np.array(states['candidate'].physical)[heat])))
            gate=dict(exact_reference=artifact_json.normalize(asdict(states['reference']))==case['samples'][index+1],
                dimensions=all(v<metrics.LIMITS[k] for k,v in errors.items()),port_torque=torque_error<.01,heat=heat_error<1e-6,
                energy=all(abs(r[1]['energy_error'])<1e-6 for r in results.values()),
                closure=all(p['accepted_closure_m']<1e-9 for r in results.values() for p in r[1]['intervals']),dense_closure=dense_closure<1e-9,
                events=all(not s.events and s.modes==modes for s in states.values()),same_clock=states['reference'].time==states['candidate'].time)
            record=dict(index=index,policies=saved,checks=gate,dimensions=errors,port_torque_error_Nm=torque_error,heat_error_J=heat_error,dense_closure_m=dense_closure,compared_times=len(union),union_times_s=union.tolist())
            records.append(record);(output/f'interval-{index:02d}.json').write_text(artifact_json.dumps(record),encoding='utf-8')
            print(dict(interval=index+1,time_s=states['candidate'].time,passed=all(gate.values())),flush=True)
            if not all(gate.values()):raise RuntimeError('Accumulated policy interval gate failed')
        report=dict(passed=before==snapshot(),sources_unchanged=before==snapshot(),source_manifest=before,warmup_s=warmup,
            policies=dict(reference=dict(tolerance=1e-8,maximum_step_s=.00005),candidate=dict(tolerance=1e-7,maximum_step_s=.0002)),
            integration_elapsed_s=totals,observed_speedup=totals['reference']/totals['candidate'],
            max_dimensions={k:max(r['dimensions'][k] for r in records) for k in metrics.LIMITS},
            max_port_torque_error_Nm=max(r['port_torque_error_Nm'] for r in records),max_heat_error_J=max(r['heat_error_J'] for r in records),
            compared_times=sum(r['compared_times'] for r in records),
            scope='Independent 50 ms accumulated continuations from original input, startup included. Dense union-of-accepted-time checks, not continuous extrema or eventful mission qualification. Physical equations/default policy unchanged.')
        (output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print({k:v for k,v in report.items() if k!='source_manifest'})
        if not report['passed']:raise RuntimeError('Source freeze failed')
    except Exception as error:
        (output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(error),completed_intervals=len(records),source_manifest=before)),encoding='utf-8')
        raise


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','reference','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();run(a.design,a.reference,a.output)
