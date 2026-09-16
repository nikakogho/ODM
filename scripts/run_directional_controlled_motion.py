"""Connected 25:1 motor, transverse cable disturbance and full rise/stop profile."""
import argparse,hashlib,sys,time
from pathlib import Path
from types import SimpleNamespace
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import directional_drive_candidate as d,body_retrieval_reference as motion,body_motion_restart as session,compiled_continuation as cp,artifact_json

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True)
    files=[Path(__file__),Path(d.__file__),Path(d.sparse.__file__),Path(d.flux.__file__),Path('scripts/implicit_flux_trial.py')]
    sources={**session.sources(),**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (q.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),ratio=25.,disturbance_m_s=[.02,.01],prospective_limits=dict(height_m=.001,speed_m_s=.005,current_difference_A=1.,actual_current_A=100.,energy_J=1e-6,final_height_error_m=.002))))
    rows=[]
    try:
        for n in (16,32):
            base_initial=d.compiled.injected(motion.fixture.initial,fixture=lambda _:motion.fixture.fixture(n))
            def initial():
                m,s,duty,info=base_initial(ratio=25.);y=np.array(s.physical);v=y[14+3*n:14+6*n].reshape(n,3);x=(np.arange(n)+.5)/n
                v[:,0]=.02*np.sinc(.5/n)*np.sin(np.pi*x);v[:,2]=.01*np.sinc(1./n)*np.sin(2*np.pi*x)
                return m,replace(s,physical=tuple(y)),duty,info
            fixture=SimpleNamespace(**{**vars(motion.fixture),'initial':initial});samples=[];next_sample=[.01]
            def advance(*args,**kwargs):
                end,report=d.hybrid_advance(*args,**kwargs)
                if end.time+1e-12>=next_sample[0]:
                    samples.append(dict(time=end.time,physical=end.physical));next_sample[0]+=.01
                return end,report
            hybrid=SimpleNamespace(**{**vars(motion.checkpoint.hybrid),'advance':advance});checkpoint=SimpleNamespace(**{**vars(motion.checkpoint),'hybrid':hybrid})
            continuation=d.compiled.injected(motion._continue,checkpoint=checkpoint);run=d.compiled.injected(motion.run,_continue=continuation,fixture=fixture)
            began=time.perf_counter();last=[-1.]
            def progress(row):
                if row['time']-last[0]>=.05:last[0]=row['time'];print(n,row['time'],row['body_height'],row['current'],flush=True)
            result=run(duration=.7,dt=.0002,stop_at=.3,tolerance=1e-8,progress=progress)
            m,state,*_=motion.checkpoint.unpack(artifact_json.dumps(result['checkpoint']))
            row=dict(cells=n,ratio=m.gear.ratio,backend='directional-colored-candidate',trace=result['trace'],samples=samples,physical=state.physical,maximum_energy_error=result['max_energy_error'],elapsed_s=time.perf_counter()-began,scope='Diagnostic physical samples, not a legacy-policy controller checkpoint; translation-only carrier, no harness orientation')
            rows.append(row);(q.output/f'{n}.json').write_text(artifact_json.dumps(row))
        errors={k:max(abs(x[k]-y[k]) for x,y in zip(rows[0]['trace'],rows[1]['trace'])) for k in ('body_height','body_vertical_speed','current')}
        checks=dict(rows=all(len(r['trace'])==3500 for r in rows),clock=all(x['time']==y['time'] for x,y in zip(rows[0]['trace'],rows[1]['trace'])),height=errors['body_height']<.001,speed=errors['body_vertical_speed']<.005,current_difference=errors['current']<1.,actual_current=max(abs(t['current']) for r in rows for t in r['trace'])<100.,energy=max(r['maximum_energy_error'] for r in rows)<1e-6,modes=all(tuple(t['modes'])==(0,2) for r in rows for t in r['trace']),final=all(abs(r['physical'][1]-.03)<.002 and abs(r['physical'][4])<.005 for r in rows),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,errors=errors,scope='Two full powered rise/stop runs with transverse cable motion and 25:1 candidate gearing. Still exact-state control, provisional parameters, no rotating harness or guide. Current criterion is a simulation screen, not verified hardware current convention or thermal duty.')
        (q.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
