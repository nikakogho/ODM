"""Retain the actual brake-entry failure and scalar types before repair."""
import argparse,hashlib,json,sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import motion_brake_handover as solver,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh report required')
    try:solver.run(json.loads(a.input.read_text()))
    except Exception as error:
        frames=[]
        for frame,_ in traceback.walk_tb(error.__traceback__):
            values={k:dict(type=type(frame.f_locals[k]).__name__,value=float(frame.f_locals[k])) for k in ('duration','limit','rollback','bridge_start') if k in frame.f_locals}
            if values:frames.append(dict(file=frame.f_code.co_filename,function=frame.f_code.co_name,values=values))
        result=dict(error=repr(error),frames=frames,parent=str(a.input.resolve()),parent_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest(),sources=solver.checkpoint.sources())
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(artifact_json.dumps(result));print(artifact_json.dumps({k:v for k,v in result.items() if k!='sources'}))
    else:raise RuntimeError('Expected historical failure was not reproduced')
