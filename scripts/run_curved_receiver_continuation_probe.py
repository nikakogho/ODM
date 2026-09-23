"""Bounded full-state integration comparison for the opt-in curved backend."""
import argparse,hashlib,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_initial_state as initial,curved_receiver_candidate as candidate,person_event_continuation as motion,artifact_json
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input-directory',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[a.input_directory/name for name in ('design.json','candidate-initial.json')]
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    before=snapshot();model,_=inputs.parse(files[0].read_bytes());y,_,doc=initial.parse(files[1].read_bytes(),model)
    a.output.mkdir(parents=True);cmd=doc['command'];d=model.base.drive_size;rows=[];evaluate=candidate.evaluator()
    # Reuse the numerical initial point, not its old backend's qualification.
    for method in ('DOP853','Radau'):
        start=time.perf_counter()
        try:
            state,report=motion.advance(model,motion.State(tuple(map(float,y))),.00005,
                mechanical=model.base.drive.mechanical,base=evaluate,heat_indices=np.r_[np.arange(d-9,d),model.size-2,model.size-1],friction_heat_indices=(d-2,d-1),
                duty_policy=lambda t,z:float(cmd['duty']),capacity_policy=lambda t,z:tuple(map(float,cmd['capacities_Nm'])),
                **{k:cmd[k] for k in ('connected','isolated','dump')},maximum_step=1e-6,tolerance=1e-8,method=method,record_intervals=True)
            row=dict(method=method,completed=True,state=asdict(state),report=report)
        except (ValueError,RuntimeError) as error:row=dict(method=method,completed=False,refusal=repr(error))
        row['wall_s']=time.perf_counter()-start;rows.append(row)
        print({k:v for k,v in row.items() if k not in ('state','report')},flush=True)
    result=dict(probe_completed=before==snapshot(),sources_unchanged=before==snapshot(),source_manifest=before,cases=rows,
        both_integrators_completed=all(row['completed'] for row in rows),trajectory_qualified=False,
        scope='50 us coupled continuation probe. New backend, borrowed initial coordinates only. No production adoption, physical qualification, event or general trajectory gate.')
    if result['both_integrators_completed']:
        first=np.array(rows[0]['state']['physical']);second=np.array(rows[1]['state']['physical'])
        result['maximum_mixed_state_difference_diagnostic']=float(max(abs(first-second)))
    (a.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    if not result['probe_completed']:raise RuntimeError('Probe sources changed')
