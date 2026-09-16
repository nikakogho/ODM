"""Longer controller replay with explicit compiled backend provenance.

Outputs are diagnostic trajectories, not original-policy controller sessions.
"""
import argparse,hashlib,json,sys,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import compiled_continuation as compiled,body_retrieval_reference as motion,body_motion_restart as session,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    baseline=json.loads(a.reference.read_text());original=baseline['snapshot']['payload']['child'];_,state,_,_,_,_,policy,_=session.unpack(json.dumps(original))
    if policy['origin_time']!=0 or state.time!=policy['duration']:p.error('Complete fresh-origin baseline motion required')
    a.output.mkdir(parents=True);sources={**session.sources(),**compiled.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    inputs={str(a.reference.resolve()):hashlib.sha256(a.reference.read_bytes()).hexdigest()}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,inputs=inputs,runtime=compiled.runtime())))
    # Immutable function-local injection; neither global module nor source-bound
    # historical session policy is mutated. Do not publish the legacy session.
    hybrid=SimpleNamespace(**{**vars(motion.checkpoint.hybrid),'advance':compiled.backend.hybrid_advance})
    checkpoint=SimpleNamespace(**{**vars(motion.checkpoint),'hybrid':hybrid})
    continuation=compiled.backend.injected(motion._continue,checkpoint=checkpoint)
    run=compiled.backend.injected(motion.run,_continue=continuation)
    started=time.perf_counter();last=[-1.]
    def progress(row):
        if row['time']-last[0]>=.05:last[0]=row['time'];print(row['time'],row['body_height'],row['current'],flush=True)
    try:
        r=run(duration=policy['duration'],dt=policy['dt'],stop_at=policy['stop_at'],tolerance=1e-8,progress=progress)
        physical=motion.checkpoint.unpack(artifact_json.dumps(r['checkpoint']))[1]
        output=dict(backend='numba-reel-v1',runtime=compiled.runtime(),trace=r['trace'],final_physical=physical.physical,time=physical.time,modes=physical.modes,maximum_energy_error=r['max_energy_error'],elapsed_s=time.perf_counter()-started,scope='Diagnostic compiled replay; no original-policy session/checkpoint published.')
        (a.output/'trajectory.json').write_text(artifact_json.dumps(output))
        errors={key:max(abs(x[key]-y[key]) for x,y in zip(r['trace'],baseline['trace'])) for key in r['trace'][0] if key!='modes'}
        checks=dict(rows=len(r['trace'])==len(baseline['trace']),clock=all(x['time']==y['time'] for x,y in zip(r['trace'],baseline['trace'])),modes=all(list(x['modes'])==list(y['modes']) for x,y in zip(r['trace'],baseline['trace'])),trajectory=max(errors.values())<1e-6,energy=r['max_energy_error']<1e-6,physical=float(np.max(abs(np.asarray(physical.physical)-state.physical)))<1e-6,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),inputs_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in inputs.items()))
        report=dict(passed=all(checks.values()),checks=checks,maximum_field_errors=errors,elapsed_s=output['elapsed_s'],scope='Same fresh 0.7 s powered motion/stop reference under compiled evaluation. No revised current rating, full harness physics or joined compiled controller restart.')
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),elapsed_s=time.perf_counter()-started)));raise
