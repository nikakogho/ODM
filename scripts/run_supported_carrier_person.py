"""First full-stiffness supported person/strap/current fixed-lock campaign."""
import argparse,hashlib,os,sys,unittest,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import supported_carrier_person as fixture,carrier_person_backend as backend,rotating_locked_core as core,artifact_json,ale_port_checkpoint as checkpoint


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    j=backend.join;l=j.legacy
    modules=(fixture,fixture.initial_drive,backend,backend.inventory,backend.inventory.k,backend.person,core,core.geometry,j,l,l.b,l.contact,l.routing,l.joint)
    files=[Path(__file__),*[Path(m.__file__) for m in modules],Path('scripts/test_supported_carrier_person.py'),Path('scripts/test_carrier_person_backend.py'),Path('scripts/test_rotating_locked_core.py')]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},
        limits=dict(energy=1e-6,closure=1e-9,spatial=1e-4,temporal=1e-5,body_drift=1e-5,current=100.,clutch=150.),
        scope='5ms gravity-loaded full-EA fixed clutch; 40kg carrier, 120kg two-segment person, two preloaded compliant straps. Ideal anchor, no full supported motion or hybrid event qualification.')))
    rows=[]
    try:
        evaluate=backend.evaluator();m,y,duty,_=fixture.initial(8);start=time.perf_counter();evaluate(m,y,duty);warmup=time.perf_counter()-start
        for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
            m,y,duty,info=fixture.initial(n);heats=np.r_[np.arange(m.drive_size-9,m.drive_size),m.size-1]
            end,report=core.advance(m,y,.005,mechanical=m.drive.mechanical,evaluate=evaluate,heat_indices=heats,clutch=True,caps=(150.,0.),duty=duty,method='Radau',maximum_step=.0005,tolerance=tol)
            _,physical=evaluate(m,end,duty,(150.,0.))
            row=dict(cells=n,tolerance=tol,initial=info,final=end.tolist(),body_endpoint=end[m.drive_size:-1].tolist(),carrier_endpoint=end[:24].tolist(),report=report,
                body_drift=float(max(abs(end[m.drive_size:m.drive_size+3]-y[m.drive_size:m.drive_size+3]))),closure=float(max(abs(physical['closure']))),strap_loads=physical['strap_loads'],current=physical['current'],modes=physical['modes'])
            rows.append(row);(a.output/f'{n}-{tol}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('initial','final','body_endpoint','carrier_endpoint')},flush=True)
        spatial=float(max(abs(np.array(rows[0]['body_endpoint']+rows[0]['carrier_endpoint'])-np.array(rows[1]['body_endpoint']+rows[1]['carrier_endpoint']))))
        temporal=float(max(abs(np.array(rows[1]['final'])-rows[2]['final'])))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_supported_carrier_person','scripts.test_carrier_person_backend','scripts.test_rotating_locked_core']))
        checks=dict(energy=max(abs(r['report']['energy_error']) for r in rows)<1e-6,closure=max(r['closure'] for r in rows)<1e-9,spatial=spatial<1e-4,temporal=temporal<1e-5,
            body_drift=max(r['body_drift'] for r in rows)<1e-5,current=max(abs(r['current']) for r in rows)<100.,clutch=max(r['report']['maximum_load'][0] for r in rows)<150.,
            loaded=all(min(r['strap_loads'])>580. for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial=spatial,temporal=temporal,warmup_s=warmup,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
