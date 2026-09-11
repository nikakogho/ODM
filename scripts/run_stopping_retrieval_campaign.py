"""Prospective powered stopping gates; brake transfer is deliberately absent."""
import argparse,hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import body_retrieval_reference as solver,artifact_json


def assess(rows):
    ends=[r['trace'][-1] for r in rows]
    quiet=[[x for x in r['trace'] if x['time']>=.6] for r in rows]
    states=[solver.checkpoint.unpack(artifact_json.dumps(r['checkpoint']))[1] for r in rows]
    error=float(np.max(abs(np.asarray(states[0].physical)-states[1].physical)))
    diff={k:abs(ends[0][k]-ends[2][k]) for k in ('body_height','body_vertical_speed','paid_length','payout_speed','current')}
    checks=dict(complete=all(abs(x['time']-.7)<1e-12 for x in ends),
        energy=max(r['max_energy_error'] for r in rows)<1e-6,
        solver_refinement=error<1e-5,
        controller_position_refinement=max(diff[k] for k in ('body_height','paid_length'))<1e-4,
        controller_speed_refinement=max(diff[k] for k in ('body_vertical_speed','payout_speed'))<.005,
        controller_current_refinement=diff['current']<.5,
        body_position=all(abs(x['body_height']-.03)<.001 for q in quiet for x in q),
        body_quiet=all(abs(x['body_vertical_speed'])<.005 for q in quiet for x in q),
        reel_quiet=all(abs(x['payout_speed'])<.005 for q in quiet for x in q),
        quiet_window_present=all(len(q)>=499 for q in quiet),
        current_envelope=all(abs(x['current'])<=121 for r in rows for x in r['trace']),
        electrical_envelope=all(42<x['bus']<80 and -9<=x['battery_current']<=90 for r in rows for x in r['trace']),
        clutch_locked_brake_disabled=all(tuple(x['modes'])==(0,2) for r in rows for x in r['trace']))
    return dict(checks=checks,solver_state_error=error,controller_endpoint_errors=diff,
        final_observations=ends,quiet_window_peak_body_speed=max(abs(x['body_vertical_speed']) for q in quiet for x in q),
        quiet_window_peak_reel_speed=max(abs(x['payout_speed']) for q in quiet for x in q))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    paths=(Path(__file__),Path(solver.__file__),Path(solver.controller.__file__),Path(solver.fixture.__file__),Path('scripts/run_supported_flux_reference.py'),Path(artifact_json.__file__))
    sources={**solver.checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources));rows=[]
    for dt,tol in ((.0002,1e-8),(.0002,1e-10),(.0001,1e-8)):
        last=[-1.]
        def progress(row):
            if row['time']-last[0]>=.05:
                last[0]=row['time'];print(dt,tol,row['time'],row['body_height'],row['body_vertical_speed'],flush=True)
        try:result=solver.run(duration=.7,stop_at=.3,dt=dt,tolerance=tol,progress=progress)
        except Exception as e:
            (a.output/'failure.json').write_text(artifact_json.dumps(dict(dt=dt,tolerance=tol,error=repr(e))));raise
        (a.output/f'{dt}-{tol}.json').write_text(artifact_json.dumps(result));rows.append(result)
    report=assess(rows);report['checks']['sources_unchanged']=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items());report['passed']=all(report['checks'].values());report['scope']=rows[0]['scope']
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
