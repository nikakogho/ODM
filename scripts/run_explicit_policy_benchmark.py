"""Opt-in warm policy comparison, including a union of accepted solver times."""
import argparse,hashlib,json,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_initial_state as initial,carrier_person_backend as backend
from scripts import person_event_continuation as motion,explicit_interval_observer as observe,finite_transfer_metrics as metrics,artifact_json
from scripts.run_selected_regression import sources


def run(design,reference,output):
    if output.exists():raise ValueError('Fresh output required')
    paths=[design,*[reference/name for name in ('manifest.json','summary.json','1e-08.json')]]
    def snapshot():return {**sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    before=snapshot();model,_=inputs.parse(design.read_bytes());manifest=json.loads(paths[1].read_text())
    parent=json.loads(paths[2].read_text());case=json.loads(paths[3].read_text());cmd=manifest['command']
    if parent.get('passed') is not True or manifest['model']!=artifact_json.normalize(asdict(model)) or manifest['observation_interval_s']!=.005:
        raise ValueError('Passing exact model and 5 ms observation reference required')
    if case['tolerance']!=1e-8 or case['maximum_step_s']!=.00005 or case['split']!=1:raise ValueError('Exact reference policy required')
    first=case['samples'][5];expected=case['samples'][6]
    if first['events'] or expected['events'] or abs(first['time']-.025)>1e-12 or abs(expected['time']-.030)>1e-12:
        raise ValueError('Event-free original 25 to 30 ms interval required')
    state=motion.State(**{**first,'physical':tuple(first['physical']),'modes':tuple(first['modes']),'events':()})
    initial.describe(model,state.physical);motion.validate_state(state)
    output.mkdir(parents=True);evaluate=initial.receiver.evaluator(backend.evaluator());d=model.base.drive_size
    heat=np.r_[np.arange(d-9,d),model.size-2,model.size-1];mechanical=model.base.drive.mechanical
    start=time.perf_counter();evaluate(model,state.physical,float(cmd['duty']),tuple(cmd['capacities_Nm']),**{k:cmd[k] for k in ('connected','isolated','dump')})
    warmup=time.perf_counter()-start;trials=[];checks=[]
    for repetition in range(3):
        results={};saved={}
        for name in (('reference','candidate') if repetition%2==0 else ('candidate','reference')):
            tolerance,step=(1e-8,.00005) if name=='reference' else (1e-7,.0002)
            advance,trace=observe.observer(model,state);start=time.perf_counter()
            final,report=advance(model,state,.005,mechanical=mechanical,base=evaluate,heat_indices=heat,friction_heat_indices=(d-2,d-1),
                duty_policy=lambda t,z:float(cmd['duty']),capacity_policy=lambda t,z:tuple(map(float,cmd['capacities_Nm'])),
                **{key:cmd[key] for key in ('connected','isolated','dump')},maximum_step=step,tolerance=tolerance,method='Radau',record_intervals=True)
            elapsed=time.perf_counter()-start;times,physical=trace()
            results[name]=(final,report,times,physical)
            saved[name]=dict(elapsed_s=elapsed,state=asdict(final),report=report,tolerance=tolerance,maximum_step_s=step,accepted_times_s=times.tolist())
            print(dict(repetition=repetition,policy=name,elapsed_s=elapsed,steps=len(times)-1),flush=True)
        union=np.unique(np.r_[results['reference'][2],results['candidate'][2]])
        errors={key:0. for key in metrics.LIMITS};torque_error=0.;peaks={name:dict(tension_N=0.,port_torque_Nm=0.,current_A=0.) for name in results}
        for t in union:
            states={name:row[3](float(t)) for name,row in results.items()}
            err=metrics.compare_temporal_states(mechanical,states['reference'],states['candidate'])
            errors={k:max(v,err[k]) for k,v in errors.items()};forces={}
            for name,y in states.items():
                _,row=observe.phase.phase.evaluate(model,y,float(cmd['duty']),tuple(cmd['capacities_Nm']),mechanical=mechanical,base=evaluate,
                    friction_heat_indices=(d-2,d-1),modes=state.modes,probe=True,**{k:cmd[k] for k in ('connected','isolated','dump')})
                forces[name]=row['port_forces'];g=y[24:24+3*mechanical.cells].reshape(mechanical.cells,3)
                peaks[name]['tension_N']=max(peaks[name]['tension_N'],float(np.max(mechanical.carrier.ea*np.maximum(0.,np.linalg.norm(g,axis=1)-1.))))
                peaks[name]['port_torque_Nm']=max(peaks[name]['port_torque_Nm'],float(max(abs(row['port_forces']))))
                peaks[name]['current_A']=max(peaks[name]['current_A'],float(abs(y[d-12])))
            torque_error=max(torque_error,float(max(abs(forces['reference']-forces['candidate']))))
        heat_error=float(max(abs(np.array(results['reference'][0].physical)[heat]-np.array(results['candidate'][0].physical)[heat])))
        gate=dict(exact_reference=artifact_json.normalize(asdict(results['reference'][0]))==expected,
            dimensions=all(v<metrics.LIMITS[k] for k,v in errors.items()),port_torque=torque_error<.01,heat=heat_error<1e-6,
            energy=all(abs(r[1]['energy_error'])<1e-6 for r in results.values()),
            closure=all(p['accepted_closure_m']<1e-9 for r in results.values() for p in r[1]['intervals']),
            events=all(not r[0].events and r[0].modes==state.modes for r in results.values()))
        trial=dict(repetition=repetition,policies=saved,checks=gate,dimensions=errors,port_torque_error_Nm=torque_error,heat_error_J=heat_error,
            compared_times=len(union),union_times_s=union.tolist(),sampled_peaks=peaks)
        trials.append(trial);checks.append(all(gate.values()));(output/f'trial-{repetition}.json').write_text(artifact_json.dumps(trial),encoding='utf-8')
    ratios=[t['policies']['reference']['elapsed_s']/t['policies']['candidate']['elapsed_s'] for t in trials]
    report=dict(passed=all(checks) and before==snapshot(),sources_unchanged=before==snapshot(),source_manifest=before,warmup_s=warmup,
        speedup_ratios=ratios,median_speedup=float(np.median(ratios)),trials_passed=checks,
        scope='One event-free 25 to 30 ms interval, three alternating warm pairs. Dense comparisons on union of accepted times, not continuous extrema bounds. Raw dense heat is not qualified; corrected endpoint heat is checked. Candidate remains opt-in, not mission or event qualification.')
    (output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print({k:v for k,v in report.items() if k!='source_manifest'})
    if not report['passed']:raise RuntimeError('Candidate policy gate failed')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','reference','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();run(a.design,a.reference,a.output)
