"""Noisy supervisor observations affect real clutch command timing."""
import argparse,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import load_transfer_reference as solver,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);paths=(Path(__file__),Path(solver.__file__),Path(solver.guard.__file__),Path(solver.controller.__file__),Path(solver.fixture.__file__),Path('scripts/run_supported_flux_reference.py'),Path(artifact_json.__file__));sources={**solver.checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}};rows=[]
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources))
    for scale in (1.,.5):
        last=[-1.]
        def progress(row):
            if row['time']-last[0]>=.01:last[0]=row['time'];print(scale,row['time'],row['current'],flush=True)
        row=solver.run_controlled(dt_scale=scale,observation_errors=(.1,.05,.1),progress=progress);rows.append(row);(a.output/f'{scale}.json').write_text(artifact_json.dumps(row))
    checks=dict(qualify=all(r['ready_to_disconnect'] for r in rows),actual_quiet_at_permission=all(abs(x['current'])<1 and abs(x['motor_speed'])<1 and abs(x['gear_torque'])<1 for r in rows for x in r['trace'] if x.get('disconnect_decision',{}).get('allow_disconnect')),dwell=all(r['quiet_time']>=.01 for r in rows),hold=all(x['payout']==0. and x['body_displacement']<1e-6 for r in rows for x in r['trace']),energy=max(r['max_sampled_energy_error'] for r in rows)<1e-6,release_refinement=abs(rows[0]['commands'][-1]['time']-rows[1]['commands'][-1]['time'])<2*rows[0]['dt'],sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    report=dict(passed=all(checks.values()),checks=checks,release_times=[r['commands'][-1]['time'] for r in rows],source_manifest=sources,scope=rows[0]['scope'])
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
