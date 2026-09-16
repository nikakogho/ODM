"""Bounded mesh scaling screen: same equations, dense versus colored Jacobian."""
import argparse, hashlib, json, sys, time, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import sparse_interval_backend as sparse, supported_scenario_inputs as inputs, compiled_continuation as cp

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    args.output.mkdir(parents=True)
    files=[Path(__file__),Path(sparse.__file__),Path(inputs.__file__),Path('scripts/test_sparse_interval_backend.py')]
    sources={**cp.sources(),**{str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    (args.output/'manifest.json').write_text(json.dumps(dict(sources=sources,runtime=cp.runtime()),indent=2))
    rows=[]
    try:
        data=inputs.example();model,state,_=inputs.initial(data)
        began=time.perf_counter();sparse.compiled.evaluate(model,np.array(state.physical),0.,caps=(0.,150.));compile_s=time.perf_counter()-began
        for n in (8,16,32,64):
            data=inputs.example();data['mechanical']['cells']=n;model,state,_=inputs.initial(data)
            results=[]
            for name,advance in [('dense',sparse.compiled.advance),('sparse',sparse.advance)]:
                began=time.perf_counter();end,report=advance(model,state,.0002)
                row=dict(cells=n,backend=name,elapsed_s=time.perf_counter()-began,physical=list(end.physical),modes=end.modes,time=end.time,report=report)
                rows.append(row);results.append(row)
                (args.output/f'{n}-{name}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k!='physical'},flush=True)
            difference=float(np.max(abs(np.array(results[0]['physical'])-results[1]['physical'])))
            if difference>=1e-6 or results[0]['modes']!=results[1]['modes']:raise RuntimeError(f'Parity failure {n}: {difference}')
        with (args.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_sparse_interval_backend'))
        checks=dict(parity=True,energy=max(abs(r['report']['energy_error']) for r in rows)<1e-6,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,compilation_s=compile_s,tests_run=tests.testsRun,speedups={str(n):rows[i]['elapsed_s']/rows[i+1]['elapsed_s'] for i,n in zip(range(0,len(rows),2),(8,16,32,64))},scope='Single 0.2 ms brake-held interval per mesh; no events, lifecycle, spatial accuracy or universal speed claim')
        (args.output/'summary.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
    except Exception as exc:
        (args.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_cases=len(rows)),indent=2));raise
