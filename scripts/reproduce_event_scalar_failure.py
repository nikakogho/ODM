"""Reproduce the archived policy failure without replacing current sources."""
import argparse,hashlib,importlib.util,json,sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import event_policy_handoff as handoff,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh report required')
    source=json.loads(a.input.read_text());converted,record=handoff.transition(source['checkpoint'])
    if record['kind']!='explicit-event-policy-handoff-v1':p.error('Historical witness required')
    m,s,e,commands,numerics,etol=handoff.cp.unpack(artifact_json.dumps(converted))
    spec=importlib.util.spec_from_file_location('odm_archived_scalar_policy',handoff.ARCHIVE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    settings={k:v for k,v in commands[-1].items() if k!='time'};settings['brake_capacity']=150.
    paths=[Path(__file__),Path(handoff.__file__),handoff.ARCHIVE,a.input]
    manifest={**handoff.cp.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    try:old.advance(m,s,.001,**settings,**numerics,event_tolerance=etol)
    except ValueError as error:
        frames=[f for f,_ in traceback.walk_tb(error.__traceback__) if f.f_code.co_filename==old.__file__]
        confirmed=str(error)=='Explicit finite interval and numerical controls' and len(frames)==1 and type(frames[0].f_locals.get('bridge_start')).__name__=='float64'
        report=dict(reproduced=confirmed,error=repr(error),source_manifest=manifest,policy_handoff=record,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in manifest.items()))
    else:report=dict(reproduced=False,error='Archived failure not observed',source_manifest=manifest,sources_unchanged=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(artifact_json.dumps(report));print(artifact_json.dumps({k:v for k,v in report.items() if k!='source_manifest'}));raise SystemExit(0 if report['reproduced'] and report['sources_unchanged'] else 1)
