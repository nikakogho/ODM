"""Audit actual fresh input states without modifying pose, parameters or command."""
import argparse,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,carrier_person_backend as backend,artifact_json
from scripts import stationary_receiver_residuals as audit
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--designs',nargs='+',type=Path,required=True);p.add_argument('--inputs',nargs='+',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists() or len(a.designs)!=len(a.inputs):p.error('Fresh output and paired design/input paths required')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in [*a.designs,*a.inputs]}}
    before=snapshot();evaluate=initial.receiver.evaluator(backend.evaluator());a.output.mkdir(parents=True);cases=[]
    for index,(design,source) in enumerate(zip(a.designs,a.inputs)):
        model,_=inputs.parse(design.read_bytes());y,construction,doc=initial.parse(source.read_bytes(),model);original=y.copy();cmd=doc['command']
        dy,row=evaluate(model,y,float(cmd['duty']),tuple(map(float,cmd['capacities_Nm'])),**{k:cmd[k] for k in ('connected','isolated','dump')})
        result=audit.assess(model,y,dy,row,cmd['capacities_Nm'])
        result.update(input_name=doc['name'],design=str(design),input=str(source),physical=y.tolist(),derivative=dy.tolist(),unchanged_state=bool(np.array_equal(y,original)),construction=construction)
        cases.append(result);(a.output/f'case-{index}.json').write_text(artifact_json.dumps(result),encoding='utf-8')
        print(dict(name=doc['name'],hold_targets_met=result['instantaneous_hold_targets_met'],failed_targets=result['failed_targets']),flush=True)
    report=dict(audit_completed=before==snapshot() and all(r['unchanged_state'] for r in cases),sources_unchanged=before==snapshot(),source_manifest=before,
        cases=len(cases),hold_targets_met=sum(r['instantaneous_hold_targets_met'] for r in cases),
        scope='Audit completion is not equilibrium acceptance. Inputs/command were not fitted, and real failed hold targets remain failed.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print({k:v for k,v in report.items() if k!='source_manifest'})
    if not report['audit_completed']:raise RuntimeError('Audit integrity failed')
