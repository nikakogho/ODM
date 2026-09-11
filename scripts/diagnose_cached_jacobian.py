"""Retain the exact input interval when a constant Jacobian fails."""
import argparse,json,sys,hashlib
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import flux_interval_cached_candidate as c,motor_hold_reference as fixture,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    m,s,_,inputs=fixture.initial();m=replace(m,gear=replace(m.gear,mesh_stiffness=1e5));y=np.array(s.physical);y[41]=inputs['required_output_torque_Nm']/1e5;s=replace(s,physical=tuple(y));commands=json.loads(a.input.read_text())['commands'];sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(c.__file__),a.input)}
    for index,row in enumerate(commands[:100]):
        settings={k:v for k,v in row.items() if k!='time'};duration=commands[index+1]['time']-row['time']
        try:s,report,_=c.advance(m,s,duration,**settings)
        except Exception as e:
            result=dict(index=index,time=s.time,state=asdict(s),model=asdict(m),duration=duration,settings=settings,error=repr(e),source_manifest=sources);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(artifact_json.dumps(result));print(index,s.time,repr(e));raise SystemExit(1)
    print('No failure in 100 intervals')
