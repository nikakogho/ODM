"""Join three verified stop endpoints to guarded brake transfer."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import motion_brake_handover as solver,artifact_json,handover_session
from scripts import event_policy_handoff


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stopping',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    if json.loads((a.stopping/'summary.json').read_text())['passed'] is not True:p.error('Stopping campaign must pass first')
    inputs=[a.stopping/name for name in ('0.0002-1e-08.json','0.0002-1e-10.json','0.0001-1e-08.json')]
    paths=[Path(__file__),Path(solver.__file__),Path(solver.controller.__file__),Path(solver.guard.__file__),Path(solver.fixture.__file__),Path(artifact_json.__file__),Path(event_policy_handoff.__file__),event_policy_handoff.ARCHIVE,*inputs,a.stopping/'summary.json']
    sources={**handover_session.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    a.output.mkdir(parents=True);(a.output/'manifest.json').write_text(artifact_json.dumps(sources));rows=[];original=[]
    for i,path in enumerate(inputs):
        source=json.loads(path.read_text());converted,policy_record=event_policy_handoff.transition(source['checkpoint']);source={**source,'checkpoint':converted};original.append(source);last=[-1.]
        def progress(row):
            if row['time']-last[0]>=.01:last[0]=row['time'];print(i,row['time'],row['current'],row['body_vertical_speed'],flush=True)
        try:row=solver.run(source,dt_scale=.5 if i==2 else 1.,progress=progress)
        except Exception as e:
            (a.output/'failure.json').write_text(artifact_json.dumps(dict(case=i,error=repr(e))));raise
        row['event_policy_handoff']=policy_record;(a.output/f'case-{i}.json').write_text(artifact_json.dumps(row));rows.append(row)
    states=[solver.checkpoint.unpack(artifact_json.dumps(r['checkpoint']))[1] for r in rows];error=float(np.max(abs(np.asarray(states[0].physical)-states[1].physical)))
    differences={k:abs(rows[0]['trace'][-1][k]-rows[2]['trace'][-1][k]) for k in ('body_height','body_vertical_speed','paid_length','payout_speed','current')}
    checks=dict(ready=all(r['ready_to_disconnect'] for r in rows),state_handoff_exact=all(tuple(solver.checkpoint.unpack(artifact_json.dumps(src['checkpoint']))[1].physical)==tuple(r['initial_physical']) for src,r in zip(original,rows)),
        energy=max(r['max_energy_error'] for r in rows)<1e-6,solver_refinement=error<1e-5,
        controller_position_refinement=max(differences[k] for k in ('body_height','paid_length'))<1e-4,
        controller_speed_refinement=max(differences[k] for k in ('body_vertical_speed','payout_speed'))<.005,
        controller_current_refinement=differences['current']<.5,
        body_stays_quiet=all(x['body_speed']<.005 and abs(x['body_height']-.03)<.001 for r in rows for x in r['trace']),
        end_brake_only=all(tuple(r['trace'][-1]['modes'])==(2,0) for r in rows),
        final_motor_unloaded=all(abs(r['trace'][-1]['current'])<1 and abs(r['trace'][-1]['motor_speed'])<1 and abs(r['trace'][-1]['gear_torque'])<1 for r in rows),
        electrical_envelope=all(abs(x['current'])<=121 and 42<x['bus']<80 and -9<=x['battery_current']<=90 for r in rows for x in r['trace']),
        sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,solver_state_error=error,controller_endpoint_errors=differences,final_observations=[r['trace'][-1] for r in rows],release_times=[r['release_time'] for r in rows],max_energy_error=max(r['max_energy_error'] for r in rows),scope=rows[0]['scope'])
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
