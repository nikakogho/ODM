"""Source-frozen compiler parity, throughput and locked-trajectory comparison."""
import argparse,hashlib,time,unittest,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import inventory_kernel as k,carrier_locked_interval as interval,compiled_continuation as cp,artifact_json
from scripts.test_carrier_current_join import fixture


def adapters():
    current=interval.current;cable=current.cable
    carrier=SimpleNamespace(**{**vars(cable.carrier),'acceleration':k.acceleration})
    fast_cable=SimpleNamespace(**{**vars(cable),'carrier':carrier,'evaluate':k.injected(cable.evaluate,carrier=carrier)})
    fast_current=SimpleNamespace(**{**vars(current),'cable':fast_cable,'evaluate':k.injected(current.evaluate,cable=fast_cable)})
    return fast_current,k.injected(interval.advance,current=fast_current)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    paths=[Path(__file__),Path(k.__file__),Path(interval.__file__),Path(interval.current.__file__),Path(interval.static.__file__),Path(interval.current.cable.__file__),Path(k.reference.__file__),Path(k.reference.reference.__file__),Path('scripts/test_inventory_kernel.py'),Path('scripts/test_carrier_current_join.py')]
    sources={**cp.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),limits=dict(derivative=1e-7,trajectory=1e-7,energy=2e-7),note='No fastmath, no global mutation, same equations; compile excluded from warm timings')))
    try:
        began=time.perf_counter()
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_inventory_kernel'))
        compile_and_tests=time.perf_counter()-began;fast,advance=adapters();m=fixture();rng=np.random.default_rng(930);states=[]
        for i in range(40):
            y=interval.current.initial(m,speed=float(rng.uniform(-.2,.2)));y[3:6]=rng.normal(size=3)*.1;y[9:15]=rng.normal(size=6)*.03;y[16:18]=rng.normal(size=2);states.append(y)
        outputs=[];timings=[]
        for evaluator in (interval.current.evaluate,fast.evaluate):
            began=time.perf_counter();out=[evaluator(m,y,.1,(.02,.03)) for y in states];timings.append(time.perf_counter()-began);outputs.append(out)
        derivative=max(float(max(abs(x[0]-y[0]))) for x,y in zip(*outputs));mode_match=all(x[1]['modes']==y[1]['modes'] for x,y in zip(*outputs))
        rows=[]
        for name,clutch,brake in [('clutch',True,False),('brake',False,True),('both',True,True)]:
            y=interval.current.initial(m,speed=0. if brake else .05)
            if clutch:y[17]=y[15]/k.reference.geometry(m.mechanical.carrier,y[6])[0]
            old,ro=interval.advance(m,y,.001,clutch=clutch,brake=brake,duty=.05)
            new,rn=advance(m,y,.001,clutch=clutch,brake=brake,duty=.05)
            row=dict(name=name,difference=float(max(abs(old-new))),reference=ro,candidate=rn,speedup=ro['elapsed_s']/rn['elapsed_s'])
            rows.append(row);(a.output/f'{name}.json').write_text(artifact_json.dumps(row));print(row,flush=True)
        checks=dict(tests=tests.wasSuccessful(),derivative=derivative<1e-7,modes=mode_match,trajectory=max(r['difference'] for r in rows)<1e-7,energy=max(abs(r[k]['energy_error']) for r in rows for k in ('reference','candidate'))<2e-7,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,tests_run=tests.testsRun,compile_and_tests_s=compile_and_tests,maximum_derivative_difference=derivative,reference_rhs_s=timings[0],candidate_rhs_s=timings[1],rhs_speedup=timings[0]/timings[1],scope='Same rotating inventory equations and three 1 ms fixed-lock trajectories; no full-travel or hybrid adoption')
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc))));raise
