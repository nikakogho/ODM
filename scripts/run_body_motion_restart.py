"""Prospective short nonlinear restart campaign; not full motion acceptance."""
import argparse
import hashlib
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import body_retrieval_reference as motion,body_motion_restart as restart,artifact_json


def assess(whole,parts):
    last=parts[-1]
    return dict(exact_physical=whole['checkpoint']==last['checkpoint'],
                exact_policy_and_history=whole['session']==last['session'],
                exact_trajectory=whole['trace']==[row for part in parts for row in part['trace']],
                energy=whole['max_energy_error']<1e-6 and last['max_energy_error']<1e-6)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    paths=[Path(__file__),Path(artifact_json.__file__)]
    sources={**restart.sources(),**{str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources))
    started=time.perf_counter();cases=[]
    try:
        for dt,tolerance in ((.0002,1e-8),(.0001,1e-8),(.0002,1e-10)):
            kwargs=dict(duration=.02,dt=dt,tolerance=tolerance)
            whole=motion.run(**kwargs);parts=[];source=None
            for boundary in (.006,.014,.02):
                part=motion.run(**kwargs,pause_at=boundary,resume=source)
                parts.append(part);source=artifact_json.dumps(part['session'])
            checks=assess(whole,parts)
            name=f'{dt}-{tolerance}'
            (a.output/f'{name}.json').write_text(artifact_json.dumps(dict(whole=whole,parts=parts,checks=checks)))
            cases.append(dict(dt=dt,tolerance=tolerance,checks=checks,max_energy_error=whole['max_energy_error']))
            print(name,checks,flush=True)
        unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items())
        report=dict(cases=cases,sources_unchanged=unchanged,passed=unchanged and all(all(row['checks'].values()) for row in cases),elapsed_s=time.perf_counter()-started,scope='20 ms nonlinear exact restart at three numerical settings. No full stopping, spatial, hardware or brake-supervisor qualification.')
        (a.output/'summary.json').write_text(artifact_json.dumps(report))
        raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=cases)))
        raise
