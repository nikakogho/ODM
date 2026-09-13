"""Prospective actual-state startup and insufficient-current counterexample."""
import argparse,hashlib,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import startup_preload as solver,artifact_json,startup_session


def assess(result,source,expect_release):
    end=result['trace'][-1];released=[r for r in result['trace'] if r['brake_capacity']==0.]
    checks=dict(exact_handoff=tuple(source['checkpoint']['payload']['interval']['payload']['hybrid']['payload']['state']['physical'])==tuple(result['initial_physical']),
                expected_release=result['ready_to_release']==expect_release,
                energy=result['max_energy_error']<1e-6,
                electrical=all(abs(r['current'])<=121 and 42<r['bus']<80 and -9<=r['battery_current']<=90 for r in result['trace']))
    if expect_release:
        checks.update(motor_only_hold=bool(released) and all(tuple(r['modes'])==(0,2) for r in released),
                      body_quiet=bool(released) and all(r['body_speed']<.005 and abs(r['payout_speed'])<.005 for r in released),
                      hold_duration=result['release_time'] is not None and abs(end['time']-result['release_time']-.02)<1e-12)
    else:
        checks.update(brake_retained=not released and all(r['brake_capacity']==150. and tuple(r['modes'])[1]==0 for r in result['trace']))
    return checks


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);input_path=Path('work/r24-motion-handover-v2/case-0.json')
    paths=[Path(__file__),Path(solver.__file__),Path(artifact_json.__file__),Path(solver.fixture.__file__),Path('scripts/run_supported_flux_reference.py'),input_path]
    sources={**startup_session.sources(),**{str(q.resolve()):hashlib.sha256(q.read_bytes()).hexdigest() for q in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(sources));source=json.loads(input_path.read_text());cases=[];started=time.perf_counter()
    try:
        for scale,limit in ((1.,120.),(.5,120.),(1.,20.)):
            last=[0.]
            def progress(row):
                if row['time']-last[0]>.01:last[0]=row['time'];print(scale,limit,row['time'],row['brake_reaction'],row['current'],flush=True)
            result=solver.run(source,dt_scale=scale,current_limit=limit,progress=progress)
            checks=assess(result,source,limit==120.)
            (a.output/f'{scale}-{limit}.json').write_text(artifact_json.dumps(dict(result=result,checks=checks)))
            cases.append(dict(scale=scale,current_limit=limit,checks=checks,release_time=result['release_time'],max_energy_error=result['max_energy_error'],endpoint=result['trace'][-1]))
        error={key:abs(cases[0]['endpoint'][key]-cases[1]['endpoint'][key]) for key in ('body_height','paid_length','body_speed','payout_speed','current')}
        refinement=max(error[k] for k in ('body_height','paid_length'))<1e-4 and max(error[k] for k in ('body_speed','payout_speed'))<.005 and error['current']<.5
        unchanged=all(hashlib.sha256(Path(q).read_bytes()).hexdigest()==h for q,h in sources.items())
        report=dict(cases=cases,endpoint_refinement=error,refinement_passed=refinement,sources_unchanged=unchanged,passed=refinement and unchanged and all(all(x['checks'].values()) for x in cases),elapsed_s=time.perf_counter()-started)
        (a.output/'summary.json').write_text(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=cases)));raise
