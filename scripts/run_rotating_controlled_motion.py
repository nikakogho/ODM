"""Centered rotating exact-state continuous tracking, not a sampled controller."""
import argparse,hashlib,os,sys,unittest,time
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import rotating_motion_policy as control,rotating_locked_core as core
from scripts import run_rotating_loaded_window as w


def tracking_checks(duration,trajectories):
    result=dict(tracks=max(abs(r['height']-r['command']['reference_height']) for c in trajectories for r in c['rows'])<.001,
                moves=all(c['rows'][-1]['height']>1e-4 for c in trajectories))
    if duration==.7:
        result['stopped']=all(abs(c['rows'][-1]['vertical_speed'])<.001 for c in trajectories)
        result['stopped_payout']=all(abs(c['rows'][-1]['payout_speed'])<.001 for c in trajectories)
    return result


def case(n,tolerance,duration,fast):
    m,y,duty,info=w.fixture.initial(n);policy=control.build(m,y,info['required_output_torque_Nm'])
    initial=y.copy();energy=fast.evaluate(m,y,duty)[1]['accounted'];defect=0.;rows=[];samples=[y.tolist()];maximum_current=0.
    def observe(model,state,*args,**kwargs):
        nonlocal maximum_current
        maximum_current=max(maximum_current,abs(float(state[24+6*n])))
        return fast.evaluate(model,state,*args,**kwargs)
    for i in range(round(duration/.025)):
        origin=i*.025
        def command(t,state):return control.command(policy,m,origin+t,state)['duty']
        y,report=core.advance(m,y,.025,mechanical=m.mechanical,evaluate=observe,heat_indices=np.arange(len(y)-9,len(y)),clutch=True,caps=(150.,0.),duty_policy=command,
            method='Radau',maximum_step=.001,tolerance=tolerance)
        defect+=report['numerical_defect'];now=(i+1)*.025;request=control.command(policy,m,now,y)
        row=dict(time=now,height=float(y[1]),vertical_speed=float(y[10]),payout_speed=float(y[15]),current=float(y[24+6*n]),
            command=request,energy_error=float(fast.evaluate(m,y,request['duty'])[1]['accounted']+defect-energy),report=report)
        rows.append(row);samples.append(y.tolist());print(dict(cells=n,tolerance=tolerance,**{k:v for k,v in row.items() if k!='report'}),flush=True)
    return dict(cells=n,tolerance=tolerance,duration=duration,policy=asdict(policy),rows=rows,samples=samples,final=y.tolist(),maximum_current=maximum_current)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=.1);a=p.parse_args()
    if a.output.exists() or a.duration not in (.1,.7):p.error('Fresh output and a declared 0.1 or 0.7 s horizon required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(control.__file__),Path(control.tracking.__file__),Path(core.__file__),Path(w.__file__),Path(w.fixture.__file__),Path(w.compiled.__file__),Path(w.compiled.k.__file__),Path('scripts/test_rotating_motion_policy.py'),Path('scripts/test_rotating_locked_core.py'),Path('scripts/test_rotating_controlled_gates.py')]
    files.append(Path(core.geometry.__file__))
    sources={**w.checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(w.artifact_json.dumps(dict(sources=sources,runtime=w.checkpoint.runtime(),numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},duration=a.duration,
        limits=dict(energy=1e-6,mesh_position=1e-4,mesh_speed=1e-3,mesh_current=.05,temporal_full_state=1e-4,current=100.,clutch=150.,final_position_error=.001,final_stop_speed=.001),
        rationale='Earlier loaded tests showed temporal errors orders below physical budgets. Test 1e-7 candidate against 1e-8 reference with explicit physical output gates, not by accepting a solver status alone.',
        scope='Centered 160kg lumped rotating carrier, ideal anchor, exact continuous-state feedback. Not the historical sampled controller, articulated-person motion or full-system acceptance.')))
    rows=[]
    try:
        fast,_=w.compiled.adapters();m,y,duty,_=w.fixture.initial(8);start=time.perf_counter();fast.evaluate(m,y,duty);warmup=time.perf_counter()-start
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            row=case(n,tol,a.duration,fast);rows.append(row);(a.output/f'{n}-{tol}.json').write_text(w.artifact_json.dumps(row))
        position=max(abs(x['height']-y['height']) for x,y in zip(rows[0]['rows'],rows[1]['rows']))
        speed=max(abs(x['vertical_speed']-y['vertical_speed']) for x,y in zip(rows[0]['rows'],rows[1]['rows']))
        current=max(abs(x['current']-y['current']) for x,y in zip(rows[0]['rows'],rows[1]['rows']))
        temporal=max(float(max(abs(np.array(x)-y))) for x,y in zip(rows[1]['samples'],rows[2]['samples']))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_rotating_motion_policy','scripts.test_rotating_locked_core','scripts.test_rotating_controlled_gates']))
        last=rows[1]['rows'][-1]
        checks=dict(energy=max(abs(r['energy_error']) for c in rows for r in c['rows'])<1e-6,mesh_position=position<1e-4,mesh_speed=speed<1e-3,mesh_current=current<.05,
            temporal=temporal<1e-4,current=max(c['maximum_current'] for c in rows)<100.,clutch=max(r['report']['maximum_load'][0] for c in rows for r in c['rows'])<150.,
            **tracking_checks(a.duration,rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,stopping_assessed=a.duration==.7,position_error=position,speed_error=speed,current_error=current,temporal=temporal,warmup_s=warmup,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(w.artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(w.artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
