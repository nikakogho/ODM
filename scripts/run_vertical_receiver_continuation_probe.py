"""Record whether the strict vertical candidate admits full-state integration."""
import argparse,hashlib,sys
from dataclasses import asdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_design_inputs as inputs,receiver_initial_state as initial,vertical_receiver_candidate as candidate,person_event_continuation as motion,artifact_json
from scripts.run_selected_regression import sources

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input-directory',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[a.input_directory/name for name in ('design.json','candidate-initial.json','summary.json')]
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    before=snapshot();model,_=inputs.parse(files[0].read_bytes());y,_,doc=initial.parse(files[1].read_bytes(),model)
    import json
    parent=json.loads(files[2].read_text())
    if parent.get('accepted') is not True or parent.get('backend')!='vertical-gravity-receiver-candidate-v1':p.error('Accepted explicit candidate operating point required')
    a.output.mkdir(parents=True);cmd=doc['command'];d=model.base.drive_size;rows=[];evaluate=candidate.evaluator()
    for method in ('DOP853','Radau'):
        try:
            state,report=motion.advance(model,motion.State(tuple(map(float,y))),.00005,
                mechanical=model.base.drive.mechanical,base=evaluate,heat_indices=np.r_[np.arange(d-9,d),model.size-2,model.size-1],friction_heat_indices=(d-2,d-1),
                duty_policy=lambda t,z:float(cmd['duty']),capacity_policy=lambda t,z:tuple(map(float,cmd['capacities_Nm'])),
                **{k:cmd[k] for k in ('connected','isolated','dump')},maximum_step=1e-6,tolerance=1e-8,method=method,record_intervals=True)
            row=dict(method=method,completed=True,state=asdict(state),report=report)
        except (ValueError,RuntimeError) as error:
            row=dict(method=method,completed=False,refusal=repr(error))
        rows.append(row);print({k:v for k,v in row.items() if k not in ('state','report')},flush=True)
    result=dict(probe_completed=before==snapshot(),sources_unchanged=before==snapshot(),source_manifest=before,cases=rows,
        both_integrators_completed=all(row['completed'] for row in rows),trajectory_qualified=False,
        scope='Domain/continuation probe only. Refusals are retained, not ignored or relabeled passing motion. No default solver change, transverse clamping, stability or timestep qualification.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    if not result['probe_completed']:raise RuntimeError('Probe sources changed')
