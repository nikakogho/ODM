"""Matched-command complete-state and elapsed-runtime backend screen."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import compiled_interval_backend as c,motor_hold_reference as fixture,flux_continuation_contract as contract


def case(fast):
    m,s,d,info=fixture.initial();m=replace(m,gear=replace(m.gear,mesh_stiffness=1e5));y=np.array(s.physical);size=14+6*m.mechanical.cells;y[size+3]=info['required_output_torque_Nm']/m.gear.mesh_stiffness;s=replace(s,physical=tuple(y));energy=fixture.h.accounted(m,s)
    advance=c.advance if fast else c.reference.advance;started=time.perf_counter();calls=0;maximum=0.;trace=[]
    for i in range(100):
        duty=float(d+.005*np.sin(2*np.pi*i/100));s,report=advance(m,s,.0002,duty=duty,clutch_capacity=1000.,brake_capacity=0.)
        calls+=sum(report['phase_calls'].values());maximum=max(maximum,abs(fixture.h.accounted(m,s)-energy));trace.append(list(s.physical))
    return dict(fast=fast,elapsed_s=time.perf_counter()-started,calls=calls,maximum_energy_error=maximum,final=list(s.physical),trace=trace,modes=s.modes,time=s.time)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True)
    files=[Path(__file__),Path(c.__file__),Path(c.kernel.__file__),Path(fixture.__file__),Path('scripts/run_supported_flux_reference.py'),Path('scripts/test_compiled_reel_kernel.py'),Path('scripts/test_compiled_interval_backend.py')]
    sources={**contract.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (q.output/'manifest.json').write_text(json.dumps(sources,indent=2));rows=[]
    try:
        start=time.perf_counter();m,s,d,_=fixture.initial();c.evaluate(m,np.asarray(s.physical),d,caps=(1000.,0.));compile_s=time.perf_counter()-start
        for fast in (False,True,True,False):
            r=case(fast);rows.append(r);(q.output/f'{len(rows)}.json').write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items() if k not in ('trace','final')},flush=True)
        maximum=max(float(np.max(abs(np.asarray(rows[0]['trace'])-r['trace']))) for r in rows[1:]);speedup=float(np.median([r['elapsed_s'] for r in rows if not r['fast']])/np.median([r['elapsed_s'] for r in rows if r['fast']]))
        with (q.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_compiled_reel_kernel','scripts.test_compiled_interval_backend']))
        checks=dict(trajectory=maximum<1e-6,energy=max(r['maximum_energy_error'] for r in rows)<1e-6,modes=all(r['modes']==rows[0]['modes'] and r['time']==rows[0]['time'] for r in rows),elapsed_improvement=speedup>1.25,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,maximum_trajectory_difference=maximum,median_speedup=speedup,compilation_s=compile_s,tests_run=tests.testsRun,scope='20 ms actual-current supported fixed-mode command replay; complete physical ledgers compared. Not full event/lifecycle qualification or current-policy checkpoint compatibility.')
        (q.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(json.dumps(dict(error=repr(exc),completed_cases=len(rows)),indent=2));raise
