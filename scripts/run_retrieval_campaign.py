"""Full-weight short powered motion with declared numerical/behavior checks."""
import argparse,hashlib,sys,platform
from pathlib import Path
import numpy as np
import scipy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import retrieval_reference as solver,artifact_json


def assess(rows):
    end=[solver.checkpoint.unpack(artifact_json.dumps(r['checkpoint']))[1] for r in rows]
    exact=float(np.max(abs(np.asarray(end[0].physical)-end[1].physical)))
    a,b=rows[0]['trace'][-1],rows[2]['trace'][-1]
    errors={key:abs(a[key]-b[key]) for key in ('body_height','body_vertical_speed','paid_length','payout_speed','current')}
    checks=dict(energy=max(r['max_energy_error'] for r in rows)<1e-6,solver_refinement=exact<1e-5,controller_position_refinement=max(errors[k] for k in ('body_height','paid_length'))<1e-4,controller_speed_refinement=max(errors[k] for k in ('body_vertical_speed','payout_speed'))<.005,controller_current_refinement=errors['current']<.5,upward_motion=all(.007<r['trace'][-1]['body_height']<.013 for r in rows),final_body_speed=all(.09<r['trace'][-1]['body_vertical_speed']<.11 for r in rows),retrieval=all(r['trace'][-1]['paid_length']<.995 for r in rows),current_envelope=all(abs(x['current'])<=121 for r in rows for x in r['trace']),electrical_domain=all(42<x['bus']<80 and -9<=x['battery_current']<=90 for r in rows for x in r['trace']),clutch_stays_locked=all(tuple(x['modes'])==(0,2) for r in rows for x in r['trace']))
    return dict(passed=all(checks.values()),checks=checks,solver_state_error=exact,controller_endpoint_errors=errors,final_observations=[r['trace'][-1] for r in rows])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);paths=(Path(__file__),Path(solver.__file__),Path(solver.fixture.__file__),Path('scripts/run_supported_flux_reference.py'),Path(artifact_json.__file__));sources={**solver.checkpoint.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}};rows=[]
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources))
    for dt,tolerance in ((.0002,1e-8),(.0002,1e-10),(.0001,1e-8)):
        last=[-1.]
        def progress(row):
            if row['time']-last[0]>=.025:last[0]=row['time'];print(dt,tolerance,row['time'],row['body_height'],row['body_vertical_speed'],flush=True)
        try:row=solver.run(.15,dt,tolerance,progress)
        except Exception as e:
            (a.output/'failure.json').write_text(artifact_json.dumps(dict(dt=dt,tolerance=tolerance,error=repr(e))));raise
        rows.append(row);(a.output/f'{dt}-{tolerance}.json').write_text(artifact_json.dumps(row))
    report=assess(rows);report['checks']['sources_unchanged']=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items());report['passed']=all(report['checks'].values());report.update(source_manifest=sources,runtime=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__),scope=rows[0]['scope']);(a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps({k:v for k,v in report.items() if k!='source_manifest'}));raise SystemExit(0 if report['passed'] else 1)
