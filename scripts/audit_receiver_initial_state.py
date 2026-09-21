"""Construct and evaluate a fresh explicit state; do not integrate or fit it."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json
from scripts.run_selected_regression import sources


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','input','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    def snapshot():return {**sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (a.design,a.input)}}
    before=snapshot();model,_=inputs.parse(a.design.read_bytes());state,construction,doc=initial.parse(a.input.read_bytes(),model)
    command=doc['command']
    derivative,row=initial.receiver.evaluate(model,state,float(command['duty']),tuple(map(float,command['capacities_Nm'])),
        **{key:command[key] for key in ('connected','isolated','dump')})
    d=model.base.drive_size; psize=model.base.person.size
    report=dict(audit_completed=before==snapshot(),source_manifest=before,construction=construction,
        input_document=doc,physical=state.tolist(),derivative=derivative.tolist(),
        equipment_acceleration_coordinates=derivative[9:18].tolist(),
        person_acceleration_coordinates=derivative[d+psize:d+2*psize].tolist(),
        terminal_acceleration_m_s2=derivative[21:24].tolist(),current_derivative_A_s=float(derivative[d-12]),
        strap_loads=row['strap_loads'],receiver_force_N=row['receiver_force'],modes=row['modes'],
        energy_J=row['energy'],accounted_J=row['accounted'],
        scope='One actual-model RHS evaluation of explicitly supplied fresh data. No equilibrium solve, elapsed motion, controller adaptation, safety or continued-state conversion.')
    if not np.all(np.isfinite(derivative)):raise ValueError('Nonfinite initial derivative')
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8')
    print({key:report[key] for key in ('audit_completed','equipment_acceleration_coordinates','person_acceleration_coordinates','terminal_acceleration_m_s2','current_derivative_A_s','scope')})
    if not report['audit_completed']:raise SystemExit(1)
