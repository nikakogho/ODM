"""Parameterized initial geometry and bounded startup/current-limit campaign."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import supported_scenario_inputs as inputs,startup_preload as startup,startup_session,compiled_continuation as compiled,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True);files=[Path(__file__),Path(inputs.__file__),Path('scripts/test_supported_scenario_inputs.py')]
    sources={**startup_session.sources(),**compiled.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (q.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=compiled.runtime())))
    (q.output/'example-input.json').write_text(artifact_json.dumps(inputs.example()))
    hybrid=SimpleNamespace(**{**vars(startup.cp.hybrid),'advance':compiled.backend.hybrid_advance})
    cp=SimpleNamespace(**{**vars(startup.cp),'hybrid':hybrid})
    continuation=compiled.backend.injected(startup._continue,cp=cp)
    run=compiled.backend.injected(startup.run,_continue=continuation);rows=[]
    try:
        for name,carry,ratio,limit,scale in [('nominal',40.,25.,100.,1.),('half_step',40.,25.,100.,.5),('lighter',20.,25.,100.,1.),('more_reduction',40.,30.,100.,1.),('insufficient_current',40.,25.,40.,1.)]:
            config=inputs.example();config['carried_dry_mass_kg']=carry;config['gear']['ratio']=ratio;m,s,derived=inputs.initial(config)
            energy=inputs.h.accounted(m,s);command=dict(time=0.,duty=0.,clutch_capacity=0.,brake_capacity=config['brake_capacity_Nm'],connected=True,isolated=False,dump=False)
            # Advance a real brake-held interval before issuing the next command;
            # do not invent a nonzero clock or duplicate time-zero commands.
            held,_=startup.cp.hybrid.advance(m,s,.0002,**{k:v for k,v in command.items() if k!='time'})
            original= startup.cp.pack(m,held,energy,[command]);began=time.perf_counter()
            r=run(dict(checkpoint=original),dt_scale=scale,current_limit=limit)
            _,end,ee,*_=startup.cp.unpack(artifact_json.dumps(r['checkpoint']))
            row=dict(name=name,configuration=config,derived=derived,current_limit=limit,step_scale=scale,ready_to_release=r['ready_to_release'],release_time=r['release_time'],maximum_energy_error=r['max_energy_error'],maximum_current=max(abs(x['current']) for x in r['trace']),final_physical=end.physical,time=end.time,modes=end.modes,trace=r['trace'],elapsed_s=time.perf_counter()-began,energy_reference_preserved=ee==energy,backend='numba-reel-v1')
            rows.append(row);(q.output/f'{name}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('trace','final_physical','configuration','derived')},flush=True)
        difference=float(np.max(abs(np.asarray(rows[0]['final_physical'])-rows[1]['final_physical'])))
        # Full state includes different physical elapsed time and accumulated heat.
        # Compare positions/rates and release timing separately, not unlike clocks.
        mechanical=float(np.max(abs(np.asarray(rows[0]['final_physical'][:38])-rows[1]['final_physical'][:38])))
        checks=dict(expected_outcomes=all(r['ready_to_release']==(r['name']!='insufficient_current') for r in rows),no_release_when_limited=rows[-1]['modes']==(0,0),energy=max(r['maximum_energy_error'] for r in rows)<1e-6,current=max(r['maximum_current'] for r in rows)<101,mechanical_refinement=mechanical<1e-4,release_time=abs(rows[0]['release_time']-rows[1]['release_time'])<.0002,reference_preserved=all(r['energy_reference_preserved'] for r in rows),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        with (q.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_supported_scenario_inputs'))
        checks['tests']=tests.wasSuccessful();report=dict(passed=all(checks.values()),checks=checks,mechanical_refinement_error=mechanical,unlike_time_full_state_difference=difference,tests_run=tests.testsRun,scope='Parameterized preattached vertical startup only; exact-state feedback, fixed 150 Nm brake, no efficiency-map/thermal/harness/launch qualification. Diagnostic output, not legacy-policy compiled supervisor sessions.')
        (q.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (q.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
