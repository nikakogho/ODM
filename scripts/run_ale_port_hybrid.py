"""Fresh rotating arrest/capacity/locking campaign with refinement."""
import argparse,hashlib,sys,unittest,time
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ale_port_hybrid as h,artifact_json,compiled_continuation as cp
from scripts.test_carrier_current_join import fixture


def case(name,n,scale,method):
    m=fixture();m=replace(m,mechanical=replace(m.mechanical,cells=n))
    if name=='brake_arrest':s=h.initial(m,speed=.01,gradient=(1.,0.,0.));caps=(0.,1.);duration=.003;duty=0.
    elif name=='capacity':s=h.initial(m,speed=0.);caps=(100.,.12);duration=.005;duty=.05
    else:
        s=h.initial(m,speed=0.,gradient=(1.,0.,0.));y=list(s.physical);y[17]=.1;s=replace(s,physical=tuple(y));caps=(1.,0.);duration=.003;duty=0.
    before=h.interval.phase.current.evaluate(m,s.physical)[1];began=time.perf_counter()
    end,row=h.advance(m,s,duration,caps=caps,duty=duty,maximum_step=2e-5*scale,method=method)
    after=h.interval.phase.current.evaluate(m,end.physical)[1]
    return dict(name=name,cells=n,scale=scale,method=method,final=asdict(end),energy_error=row['energy_error'],angular_error=float(max(abs(after['angular_momentum']-before['angular_momentum']))),momentum_error=float(max(abs(after['momentum']-before['momentum']))),closure_error=float(max(abs(after['closure']))),wall_s=time.perf_counter()-began)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),*Path('scripts').glob('*ale_port*.py'),*Path('scripts').glob('*ale_event_sync*.py'),*Path('scripts').glob('*carrier*.py')]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),limits=dict(energy=2e-7,angular=1e-5,momentum=1e-9,closure=1e-9,mesh_endpoint=1e-3,mesh_event=1e-4,time_state=1e-6,time_event=1e-7),scope='Short EA100 rotating clutch/brake hybrid cases, no full-stiffness travel or persistent checkpoint contract')))
    rows=[]
    try:
        for name in ('brake_arrest','capacity','clutch_arrest'):
            for n,scale,method in [(8,1.,'DOP853'),(16,1.,'DOP853'),(16,.5,'RK45')]:
                row=case(name,n,scale,method);rows.append(row);(a.output/f'{name}-{n}-{method}.json').write_text(artifact_json.dumps(row));print({**{k:v for k,v in row.items() if k!='final'},'events':row['final']['events'],'modes':row['final']['modes']},flush=True)
        mesh=max(float(max(abs(np.array(rows[i]['final']['physical'][:24])-rows[i+1]['final']['physical'][:24]))) for i in (0,3,6))
        temporal=max(float(max(abs(np.array(rows[i+1]['final']['physical'])-rows[i+2]['final']['physical']))) for i in (0,3,6))
        same_events=all(len(r['final']['events'])==1 for r in rows)
        event_mesh=max(abs(rows[i]['final']['events'][0]['time']-rows[i+1]['final']['events'][0]['time']) for i in (0,3,6)) if same_events else float('inf')
        event_time=max(abs(rows[i+1]['final']['events'][0]['time']-rows[i+2]['final']['events'][0]['time']) for i in (0,3,6)) if same_events else float('inf')
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_ale_port_phase','scripts.test_ale_event_sync','scripts.test_ale_port_event_interval','scripts.test_ale_port_hybrid']))
        expected={'brake_arrest':(2,0),'capacity':(0,1),'clutch_arrest':(0,2)}
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<2e-7,momentum=max(r['momentum_error'] for r in rows)<1e-9,angular=max(r['angular_error'] for r in rows)<1e-5,closure=max(r['closure_error'] for r in rows)<1e-9,mesh=mesh<1e-3,time=temporal<1e-6,event_mesh=event_mesh<1e-4,event_time=event_time<1e-7,one_event=same_events,modes=all(tuple(r['final']['modes'])==expected[r['name']] for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==v for f,v in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,endpoint_mesh=mesh,temporal=temporal,event_mesh=event_mesh,event_time=event_time,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
