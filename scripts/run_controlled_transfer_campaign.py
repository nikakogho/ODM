"""Source-bound transfer qualification with fixed behavior/refinement gates."""
import argparse,hashlib,platform,sys
from pathlib import Path
import numpy as np
import scipy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import load_transfer_reference as solver,artifact_json


def assess(rows):
    # Solver refinement is compared at identical commands/times; controller
    # refinement has a different release time and is compared on shared time.
    states=[solver.checkpoint.unpack(artifact_json.dumps(r['checkpoint']))[1] for r in rows]
    state_error=float(np.max(abs(np.asarray(states[0].physical)-states[1].physical)))
    a,b=rows[0]['trace'][:-1],rows[2]['trace'][:-1]
    times=np.asarray([r['time'] for r in a]);tb=np.asarray([r['time'] for r in b]);valid=(times>=tb[0])&(times<=tb[-1]);errors={}
    for key in ('current','motor_speed','gear_torque'):
        errors[key]=float(np.max(abs(np.asarray([r[key] for r in a])[valid]-np.interp(times[valid],tb,[r[key] for r in b]))))
    release_error=abs(a[-1]['time']-b[-1]['time'])
    checks=dict(ready=all(r['ready_to_disconnect'] for r in rows),sampled_dwell=all(r['quiet_time']>=.01 for r in rows),brake_holds=all(x['payout']==0. and x['body_displacement']<1e-6 for r in rows for x in r['trace']),energy=max(r['max_sampled_energy_error'] for r in rows)<1e-6,solver_refinement=state_error<1e-6,controller_current_refinement=errors['current']<.5,controller_speed_refinement=errors['motor_speed']<.5,controller_torque_refinement=errors['gear_torque']<.5,release_time_refinement=release_error<2*rows[0]['dt'],disconnect_only_after_dwell=all(r['commands'][-1]['clutch_capacity']==0. and all(c['clutch_capacity']==1000. for c in r['commands'][:-1]) for r in rows))
    return dict(passed=all(checks.values()),checks=checks,solver_state_error=state_error,controller_trace_errors=errors,release_time_error=release_error)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);paths=(Path(__file__),Path(solver.__file__),Path(solver.controller.__file__),Path(solver.guard.__file__),Path(solver.fixture.__file__),Path('scripts/run_supported_flux_reference.py'),Path(artifact_json.__file__));sources={**solver.checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}};rows=[]
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources))
    for tolerance,scale in ((1e-8,1.),(1e-10,1.),(1e-8,.5)):
        last=[-1.]
        def progress(row):
            if row['time']-last[0]>=.01:last[0]=row['time'];print(tolerance,scale,row['time'],row['current'],row['gear_torque'],flush=True)
        try:row=solver.run_controlled(tolerance=tolerance,dt_scale=scale,progress=progress)
        except Exception as e:
            (a.output/'failure.json').write_text(artifact_json.dumps(dict(tolerance=tolerance,scale=scale,error=repr(e))));raise
        rows.append(row);(a.output/f'{tolerance}-{scale}.json').write_text(artifact_json.dumps(row))
    report=assess(rows);report['checks']['sources_unchanged']=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items());report['passed']=all(report['checks'].values());report.update(source_manifest=sources,runtime=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),scope=rows[0]['scope'])
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
