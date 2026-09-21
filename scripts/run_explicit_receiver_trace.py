"""Sampled longer explicit-input witness with owned interval diagnostics."""
import argparse,hashlib,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json
from scripts import carrier_person_backend as backend,person_event_continuation as motion,finite_transfer_metrics as metrics
from scripts.run_selected_regression import sources


def count(value):
    n=int(value)
    if not 2<=n<=20:raise argparse.ArgumentTypeError('2 to 20 five-millisecond observation intervals required')
    return n


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','input','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--steps',type=count,default=10);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (a.design,a.input)}}
    before=snapshot();model,_=inputs.parse(a.design.read_bytes());y,_,doc=initial.parse(a.input.read_bytes(),model)
    if len(model.base.person.segments)!=2:p.error('Current dimensional comparison requires two segments')
    cmd=doc['command'];d=model.base.drive_size;mechanical=model.base.drive.mechanical
    heat=np.r_[np.arange(d-9,d),model.size-2,model.size-1]
    evaluate=initial.receiver.evaluator(backend.evaluator());started=time.perf_counter();a.output.mkdir(parents=True)
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=before,model=asdict(model),command=cmd,steps=a.steps,observation_interval_s=.005)),encoding='utf-8')
    cases=[]
    try:
        for tolerance,step,split in ((1e-7,.0001,1),(1e-8,.00005,1),(1e-8,.00005,2)):
            state=motion.State(tuple(map(float,y)));samples=[asdict(state)];reports=[]
            for index in range(a.steps):
                for _ in range(split):
                    state,report=motion.advance(model,state,.005/split,mechanical=mechanical,base=evaluate,
                        heat_indices=heat,friction_heat_indices=(d-2,d-1),
                        duty_policy=lambda t,z:float(cmd['duty']),capacity_policy=lambda t,z:tuple(map(float,cmd['capacities_Nm'])),
                        **{key:cmd[key] for key in ('connected','isolated','dump')},
                        maximum_step=step,tolerance=tolerance,method='Radau',record_intervals=True)
                    initial.describe(model,state.physical);reports.append(report)
                    if abs(report['energy_error'])>=1e-6 or any(r['accepted_closure_m']>=1e-9 for r in report['intervals']):
                        raise RuntimeError('Per-interval energy or accepted-state closure gate failed')
                samples.append(asdict(state))
                # Retain completed progress even if a later interval refuses.
                filename=f'{tolerance}'+('-split' if split==2 else '')+'.json'
                case=dict(tolerance=tolerance,maximum_step_s=step,split=split,samples=samples,reports=reports)
                (a.output/filename).write_text(artifact_json.dumps(case),encoding='utf-8')
                print(dict(tolerance=tolerance,split=split,observation=index+1,time=state.time),flush=True)
            cases.append(case)
        comparisons=[]
        for left,right in ((cases[0],cases[1]),(cases[1],cases[2])):
            maximum={key:0. for key in metrics.LIMITS};heat_error=0.;same_modes=True
            for arow,brow in zip(left['samples'],right['samples']):
                if abs(arow['time']-brow['time'])>1e-12:raise ValueError('Common observation clock required')
                error=metrics.compare_temporal_states(mechanical,arow['physical'],brow['physical'])
                maximum={key:max(value,error[key]) for key,value in maximum.items()}
                heat_error=max(heat_error,float(np.max(abs(np.array(arow['physical'])[heat]-np.array(brow['physical'])[heat]))))
                same_modes &= arow['modes']==brow['modes']
            comparisons.append(dict(dimensions=maximum,heat_J=heat_error,same_modes=same_modes))
        intervals=[r for case in cases for report in case['reports'] for r in report['intervals']]
        checks=dict(dimensions=all(v<metrics.LIMITS[k] for c in comparisons for k,v in c['dimensions'].items()),
            heat=all(c['heat_J']<1e-6 for c in comparisons),modes=all(c['same_modes'] for c in comparisons),
            energy=all(abs(r['energy_error'])<1e-6 for r in intervals),
            geometry=all(r['accepted_closure_m']<1e-9 for r in intervals),
            sample_counts=all(len(c['samples'])==a.steps+1 for c in cases),
            final_clock=all(abs(c['samples'][-1]['time']-a.steps*.005)<1e-12 for c in cases),sources_unchanged=before==snapshot())
        result=dict(passed=all(checks.values()),checks=checks,comparisons=comparisons,
            max_accepted_closure_m=max(r['accepted_closure_m'] for r in intervals),
            maximum_interval_energy_error_J=max(abs(r['energy_error']) for r in intervals),
            accepted_steps=sum(r['accepted_steps'] for r in intervals),rhs_calls=sum(r['calls'] for r in intervals),
            elapsed_s=time.perf_counter()-started,source_manifest=before,
            scope='Same explicit held-command case, sampled every 5 ms, temporal and split comparisons. Geometry checked over accepted solver states. Not equilibrium, spatial convergence of the full trace or physical validation.')
        (a.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
        print({k:v for k,v in result.items() if k!='source_manifest'})
        if not result['passed']:raise RuntimeError('Explicit trace comparison failed')
    except Exception as error:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(error),completed_cases=len(cases))),encoding='utf-8')
        raise
