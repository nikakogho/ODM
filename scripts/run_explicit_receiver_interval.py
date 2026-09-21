"""Short two-resolution trajectory from explicit fresh inputs and constant command.

No supported-fixture rebuilding, inferred equilibrium or automatic controller.
The existing event/energy-aware physical integrator owns the actual motion.
"""
import argparse
from dataclasses import asdict
import hashlib
from pathlib import Path
import sys
import time
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json
from scripts import carrier_person_backend as backend,person_event_continuation as motion,finite_transfer_metrics as metrics
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','input','output'):p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--duration',type=float,default=.002);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    if not np.isfinite(a.duration) or not .0001<=a.duration<=.005:p.error('Duration from 0.1 to 5 ms required for this short gate')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (a.design,a.input)}}
    before=snapshot();model,_=inputs.parse(a.design.read_bytes());y,construction,doc=initial.parse(a.input.read_bytes(),model)
    # Current dimensional comparison explicitly owns the two-segment layout.
    if len(model.base.person.segments)!=2:p.error('This trajectory comparison currently requires two segments; constructor supports other counts')
    cmd=doc['command'];d=model.base.drive_size;mechanical=model.base.drive.mechanical
    heat=np.r_[np.arange(d-9,d),model.size-2,model.size-1];friction=(d-2,d-1)
    evaluate=initial.receiver.evaluator(backend.evaluator());cases=[];a.output.mkdir(parents=True);started=time.perf_counter()
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=before,model=asdict(model),command=cmd,duration_s=a.duration,
        scope='Explicit fresh initial state, constant command, two effective temporal resolutions. No fixture preload or controller reconstruction.')),encoding='utf-8')
    try:
        for tolerance,step,chunks in ((1e-7,.0001,1),(1e-8,.00005,1),(1e-8,.00005,2)):
            state=motion.State(tuple(map(float,y)))
            reports=[]
            for _ in range(chunks):
                state,report=motion.advance(model,state,a.duration/chunks,mechanical=mechanical,base=evaluate,
                    heat_indices=heat,friction_heat_indices=friction,
                    duty_policy=lambda t,z:float(cmd['duty']),capacity_policy=lambda t,z:tuple(map(float,cmd['capacities_Nm'])),
                    **{key:cmd[key] for key in ('connected','isolated','dump')},
                    maximum_step=min(step,a.duration/chunks),tolerance=tolerance,method='Radau')
                reports.append(report)
            result=dict(tolerance=tolerance,maximum_step_s=step,chunks=chunks,initial=y.tolist(),state=asdict(state),reports=reports,
                report=dict(energy_error=sum(r['energy_error'] for r in reports)))
            cases.append(result);suffix='-split' if chunks>1 else ''
            (a.output/f'{tolerance}{suffix}.json').write_text(artifact_json.dumps(result),encoding='utf-8')
            print(dict(tolerance=tolerance,time=state.time,energy_error_J=report['energy_error'],modes=state.modes),flush=True)
        first=np.array(cases[0]['state']['physical']);second=np.array(cases[1]['state']['physical'])
        errors=metrics.compare_temporal_states(mechanical,first,second)
        split=np.array(cases[2]['state']['physical']);split_errors=metrics.compare_temporal_states(mechanical,second,split)
        checks={key:value<metrics.LIMITS[key] for key,value in errors.items()}
        checks.update(energy=all(abs(row['report']['energy_error'])<1e-6 for row in cases),
            each_chunk_energy=all(abs(r['energy_error'])<1e-6 for row in cases for r in row['reports']),
            same_modes=all(row['state']['modes']==cases[0]['state']['modes'] for row in cases),
            final_clock=all(abs(row['state']['time']-a.duration)<1e-12 for row in cases),
            heat_refinement=float(np.max(abs(first[heat]-second[heat])))<1e-6,
            split_heat_refinement=float(np.max(abs(split[heat]-second[heat])))<1e-6,
            split_dimensional=all(value<metrics.LIMITS[key] for key,value in split_errors.items()),
            split_numerical_ledgers=all(abs(cases[1]['state'][key]-cases[2]['state'][key])<1e-6 for key in ('numerical_defect','projection_work')),
            sources_unchanged=before==snapshot())
        result=dict(passed=all(checks.values()),checks=checks,temporal_dimensional_errors=errors,construction=construction,
                    split_dimensional_errors=split_errors,elapsed_s=time.perf_counter()-started,source_manifest=before,
                    scope='A short two-segment constant-command trajectory from explicit fresh data. Not equilibrium, robust control, a spatial mesh campaign, full travel or real hardware qualification.')
        (a.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({key:value for key,value in result.items() if key!='source_manifest'})
        if not result['passed']:raise RuntimeError('Explicit-state short trajectory gate failed')
    except Exception as error:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(error),completed_cases=len(cases))),encoding='utf-8')
        raise
