"""Replay a retained failure interval under new code, explicitly not a restart claim."""
import argparse,json,hashlib,sys
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import run_implicit_lifecycle_candidate as run,variational_restart as common


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('failure',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    original=json.loads(a.failure.read_text());manifest=run.sources();allowed={'scripts/implicit_drive_trial.py','scripts/implicit_hybrid_candidate.py','scripts/implicit_capture_candidate.py','scripts/run_implicit_lifecycle_candidate.py'}
    for name,digest in original['source_manifest'].items():
        if name.replace('\\','/') not in allowed and hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:raise ValueError('Original physical sources changed')
    m=common.restore(run.d.Model(run.w.Model(),run.d.electrical.from_inputs(run.reference())),original['model']);raw=original['environment']
    env=run.e.Environment(m.mechanical,tuple(common.restore(run.e.Spring(run.e.Point('upper'),run.e.Point('hook'),0.,0.),row) for row in raw['springs']),common.restore(run.e.dissipation.Parameters(),raw['dissipation']),common.restore(run.e.bending.Parameters(),raw['bending']),common.restore(run.e.self_contact.Parameters(),raw['self_contact']))
    target=common.restore(run.c.Receiver(),original['receiver']);raw=original['final_state'];hybrid=raw['hybrid'];drive=common.restore(run.d.initial(m),hybrid['drive']);events=tuple({**event,'before':tuple(event['before']),'after':tuple(event['after'])} for event in hybrid['events'])
    state=run.c.State(run.h.State(drive,None if hybrid['modes'] is None else tuple(hybrid['modes']),hybrid['projection_work'],events),None if raw['anchor'] is None else tuple(raw['anchor']),raw['crossed'],raw['failed'],raw['fracture_heat'],tuple(raw['events']))
    capacity,request,brake=original['supervisor']['held'];end=run.implicit.step(m,env,target,state,original['outer_dt'],clutch_capacity=capacity,request=request,brake_capacity=brake,tolerance=original['tolerance']);error=abs(run.c.accounted(m,env,target,end)-original['energy_reference'])
    result=dict(passed=error<1e-6 and manifest==run.sources(),energy_error=error,initial_time=state.hybrid.drive.time,final_time=end.hybrid.drive.time,final_state=asdict(end),original_report_sha256=hashlib.sha256(a.failure.read_bytes()).hexdigest(),sources=manifest,sources_unchanged=manifest==run.sources(),scope='Re-evaluated retained failure interval under changed numerical code, NOT source-equivalent continuation or lifecycle acceptance')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k not in ('final_state','sources')});raise SystemExit(0 if result['passed'] else 1)
