"""Fresh fixed-lock trajectory, mesh and independent-solver checks."""
import argparse,hashlib,sys,unittest
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import carrier_locked_interval as c,artifact_json,compiled_continuation as cp
from scripts.test_carrier_current_join import fixture


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    paths=[Path(__file__),Path(c.__file__),Path(c.current.__file__),Path(c.static.__file__),Path(c.current.cable.__file__),Path(c.static.c.__file__),Path(c.static.c.reference.__file__),Path('scripts/test_carrier_static_ports.py'),Path('scripts/test_carrier_locked_interval.py'),Path('scripts/test_carrier_current_join.py')]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),limits=dict(energy=2e-7,closure=1e-9,lock=1e-11,mesh=1e-3,time=1e-6),duration=.005,scope='EA100 rotating current, fixed clutch/brake/both, no transitions')))
    rows=[]
    try:
        for name,clutch,brake in [('clutch',True,False),('brake',False,True),('both',True,True)]:
            for n,step,method in [(8,1e-5,'DOP853'),(16,1e-5,'DOP853'),(16,5e-6,'RK45')]:
                m=fixture();m=replace(m,mechanical=replace(m.mechanical,cells=n));y=c.current.initial(m,speed=0. if brake else .05)
                if clutch:y[17]=y[15]/c.static.c.geometry(m.mechanical.carrier,y[6])[0]
                end,row=c.advance(m,y,.005,clutch=clutch,brake=brake,duty=.05,maximum_step=step,method=method)
                report=c.current.evaluate(m,end,.05)[1];radius=c.static.c.geometry(m.mechanical.carrier,end[6])[0]
                lock_error=max(abs(end[17]-end[15]/radius) if clutch else 0.,abs(end[6]-y[6]) if brake else 0.,abs(end[15]) if brake else 0.)
                row.update(name=name,cells=n,method=method,step=step,lock_error=lock_error,closure_error=float(max(abs(report['closure']))),final=end.tolist())
                rows.append(row);(a.output/f'{name}-{n}-{method}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k!='final'},flush=True)
        mesh=max(float(max(abs(np.array(rows[i]['final'][:24])-rows[i+1]['final'][:24]))) for i in (0,3,6))
        temporal=max(float(max(abs(np.array(rows[i+1]['final'])-rows[i+2]['final']))) for i in (0,3,6))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_carrier_static_ports','scripts.test_carrier_locked_interval','scripts.test_carrier_current_join']))
        checks=dict(energy=max(abs(r['energy_error']) for r in rows)<2e-7,closure=max(r['closure_error'] for r in rows)<1e-9,lock=max(r['lock_error'] for r in rows)<1e-11,mesh=mesh<1e-3,time=temporal<1e-6,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,mesh=mesh,temporal=temporal,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(artifact_json.dumps(result));raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
