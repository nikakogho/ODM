"""Source-frozen launch scenarios and tests; preserves numerical/design split."""
import argparse,contextlib,json,time,unittest
from pathlib import Path
from scripts import n06_launch as launch,artifact_json


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);before=launch.sources();began=time.perf_counter()
    modules=['scripts.test_n06_launch','scripts.test_passive_rate_quadrature','scripts.test_n05_supported','scripts.test_n05_mission',
        'scripts.test_n04_model','experiments.test_variational_capture','experiments.test_variational_environment',
        'experiments.test_variational_electrical','experiments.test_variational_hybrid','experiments.test_variational_ports']
    with (output/'tests.log').open('w',encoding='utf-8') as log:
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(modules))
    print(dict(tests=tests.testsRun,passed=tests.wasSuccessful()),flush=True)
    cases={}
    if tests.wasSuccessful():
        for case,duration in (('hit',2.),('miss',2.),('partial',2.),('weak_receiver',1.),('command_loss',.3),('interrupted',.7),('end_of_line',.7)):
            with (output/(case+'.log')).open('w',encoding='utf-8') as log,contextlib.redirect_stdout(log):
                cases[case]=launch.run(output/case,case=case,duration=duration)
            print(dict(case=case,numerical_pass=cases[case]['numerical_pass'],expected=cases[case]['expected_outcome'],elapsed_s=cases[case]['elapsed_s']),flush=True)
        with (output/'refined.log').open('w',encoding='utf-8') as log,contextlib.redirect_stdout(log):
            cases['refined']=launch.run(output/'refined',tolerance=1e-8,maximum_step=.001)
        print(dict(case='refined',numerical_pass=cases['refined']['numerical_pass'],expected=cases['refined']['expected_outcome']),flush=True)
    result=dict(tests=tests.testsRun,tests_passed=tests.wasSuccessful(),failures=len(tests.failures),errors=len(tests.errors),
        cases={k:{field:v[field] for field in ('numerical_pass','expected_outcome','error','final_phase','maximum_energy_error_J','elapsed_s','peaks')} for k,v in cases.items()},
        sources=before,sources_unchanged=before==launch.sources(),elapsed_s=time.perf_counter()-began,
        scope='Focused same-store reduced launch qualification. Refinement/restart comparisons and browser QA are separate seal obligations.')
    result['passed']=result['tests_passed'] and result['sources_unchanged'] and len(cases)==8 and all(v['numerical_pass'] and v['expected_outcome'] for v in cases.values())
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','cases')},flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.output)['passed'] else 1)
