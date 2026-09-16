"""Full 0.7 s stop profile with fresh larger meshes and unchanged controller."""
import argparse,hashlib,json,sys,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import sparse_continuation as sparse,body_retrieval_reference as motion,body_motion_restart as session,artifact_json

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    baseline=json.loads(q.reference.read_text());trace=baseline['trace']
    if trace[-1]['time']!=.7 or len(trace)!=3500:p.error('Expected 0.7 s baseline with 3500 samples')
    q.output.mkdir(parents=True);sources={**session.sources(),**sparse.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};inputs={str(q.reference.resolve()):hashlib.sha256(q.reference.read_bytes()).hexdigest()}
    (q.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,inputs=inputs,runtime=sparse.dense.runtime(),prospective_limits=dict(height_m=.001,speed_m_s=.005,current_A=1.,energy_J=1e-6))))
    rows=[]
    try:
        for n in (8,16):
            initial=sparse.sparse.compiled.injected(motion.fixture.initial,fixture=lambda _:motion.fixture.fixture(n))
            fixture=SimpleNamespace(**{**vars(motion.fixture),'initial':initial})
            hybrid=SimpleNamespace(**{**vars(motion.checkpoint.hybrid),'advance':sparse.hybrid_advance})
            checkpoint=SimpleNamespace(**{**vars(motion.checkpoint),'hybrid':hybrid})
            continuation=sparse.sparse.compiled.injected(motion._continue,checkpoint=checkpoint)
            run=sparse.sparse.compiled.injected(motion.run,_continue=continuation,fixture=fixture)
            began=time.perf_counter();last=[-1.]
            def progress(row):
                if row['time']-last[0]>=.05:last[0]=row['time'];print(n,row['time'],row['body_height'],row['current'],flush=True)
            result=run(duration=.7,dt=.0002,stop_at=.3,tolerance=1e-8,progress=progress)
            _,state,*_=motion.checkpoint.unpack(artifact_json.dumps(result['checkpoint']))
            row=dict(cells=n,backend='numba-colored-reel-v1',trace=result['trace'],physical=state.physical,maximum_energy_error=result['max_energy_error'],elapsed_s=time.perf_counter()-began)
            rows.append(row);(q.output/f'{n}.json').write_text(artifact_json.dumps(row))
        errors=[]
        for cells,a,b in [(4,trace,rows[0]['trace']),(8,rows[0]['trace'],rows[1]['trace'])]:
            errors.append(dict(cells=[cells,cells*2],**{k:max(abs(x[k]-y[k]) for x,y in zip(a,b)) for k in ('body_height','body_vertical_speed','current')}))
        fine=errors[-1];checks=dict(height=fine['body_height']<.001,speed=fine['body_vertical_speed']<.005,current=fine['current']<1.,energy=max(r['maximum_energy_error'] for r in rows)<1e-6,clock=all(len(r['trace'])==3500 and all(x['time']==y['time'] for x,y in zip(trace,r['trace'])) for r in rows),modes=all(tuple(t['modes'])==(0,2) for r in rows for t in r['trace']),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),inputs_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in inputs.items()))
        report=dict(passed=all(checks.values()),checks=checks,errors=errors,scope='Preattached translating full-stiffness rise and powered stop; diagnostic traces only, no legacy-policy sparse controller checkpoint, no rotating guides or slack validation')
        (q.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
