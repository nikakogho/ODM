"""Recompute physical brake reactions from saved unloading states.

Current near zero alone does not demonstrate which component holds the load.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import carrier_person_backend as backend,supported_carrier_person as fixture
from scripts import rotor_unload_adapter as control,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    summary=json.loads((a.input/'summary.json').read_text());a.output.mkdir(parents=True)
    inputs=[a.input/'summary.json',*[a.input/f'{n}-{tol}.json' for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8))]]
    files=[Path(__file__),Path(control.__file__),Path(control.reference.__file__),Path(backend.__file__),Path(backend.inventory.__file__),Path(backend.inventory.k.__file__),Path(backend.person.__file__),Path(backend.join.__file__),Path(fixture.__file__),*inputs]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};rows=[];evaluate=backend.evaluator()
    for file in inputs[1:]:
        case=json.loads(file.read_text());m,_,_,_=fixture.initial(case['cells']);initial=np.array(case['initial']);values=control.observation(m,initial);t0=case['steps'][0]['time']-.005;trace=[]
        for step in case['steps']:
            y=np.array(step['physical']);duty,_=control.command(m,y,initial_delta=float(values[3]),initial_current=float(values[0]),elapsed=max(0.,step['time']-t0))
            _,actual=evaluate(m,y,duty,(150.,150.))
            trace.append(dict(time=step['time'],clutch_Nm=float(actual['port_forces'][0]),brake_Nm=float(actual['port_forces'][1]),current_A=float(actual['current']),mesh_Nm=float(actual['mesh_torque']),modes=actual['modes'],person_speed=step['person_speed'],person_position=step['person_position']))
        rows.append(dict(cells=case['cells'],tolerance=case['tolerance'],trace=trace))
    checks=dict(parent_passed=summary['passed'] is True,all_locked=all(r['modes']==(0,0) for c in rows for r in c['trace']),capacities=all(max(abs(r['clutch_Nm']),abs(r['brake_Nm']))<150 for c in rows for r in c['trace']),brake_carries_nonzero_load=all(abs(c['trace'][-1]['brake_Nm'])>1. for c in rows),low_final_mesh_torque=all(abs(c['trace'][-1]['mesh_Nm'])<1. for c in rows),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,cases=rows,sources=sources,scope='Independent saved-state reaction recomputation, not an independent physical model or proof of safe human support. Person motion reported separately from rotor quietness.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result));print(dict(passed=result['passed'],checks=checks,final=[c['trace'][-1] for c in rows]));raise SystemExit(0 if result['passed'] else 1)
