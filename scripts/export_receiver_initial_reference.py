"""Export only a saved run's original initial state as editable fresh inputs.

Never converts an evolved endpoint into a new zero-clock state. A current-
balance duty is explicitly calculated, not represented as measured control.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_initial_state as initial,receiver_design_inputs as inputs,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('design','origin','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    model,_=inputs.parse(a.design.read_bytes());origin=json.loads(a.origin.read_text())
    if json.loads(artifact_json.dumps(asdict(model)))!=origin['model']:
        raise ValueError('Exact original model required; this exporter does not adapt old states')
    state=np.array(origin['initial']);values=initial.describe(model,state)
    c=model.base.drive.gear.circuit
    # The present reciprocal circuit uses kt for both torque and back EMF.
    duty=((c.motor_resistance+c.esc_resistance)*values['current_A']+c.kt*values['equipment_v'][7])/values['bus_V']
    source=f"Saved original initial state only: {a.origin.resolve()} SHA256 {hashlib.sha256(a.origin.read_bytes()).hexdigest()}. Provisional simulation data, not measured hardware."
    doc=dict(schema='fresh-receiver-state-v1',name='Explicit original receiver reference; not measured',units='SI-radians',values=values,
             provenance={key:dict(status='assumed',source=source) for key in initial.FIELDS},
             command=dict(duty=float(duty),capacities_Nm=[150.,0.],connected=True,isolated=False,dump=False))
    doc['provenance']['command']=dict(status='assumed',source='Model current-balance duty with explicitly assumed 150 Nm clutch and free brake; not a measured command or a full equilibrium solve.')
    encoded=artifact_json.dumps(doc);restored,_,_=initial.parse(encoded.encode(),model)
    if not np.array_equal(restored,state):raise ValueError('Exact original initial-state roundtrip required')
    a.output.mkdir(parents=True);(a.output/'initial.json').write_text(encoded,encoding='utf-8')
    files=(Path(__file__),Path(initial.__file__),Path(inputs.__file__),a.design,a.origin)
    (a.output/'manifest.json').write_text(json.dumps(dict(sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},scope='Original initial physical state only; no evolved state, event history or numerical ledger conversion.'),indent=2),encoding='utf-8')
    print(dict(exported=True,initial_state_values=len(state),duty=float(duty)))
