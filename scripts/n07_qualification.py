"""Focused source-frozen regression for the continuous supported mission join."""
import argparse,hashlib,time,unittest
from pathlib import Path
from scripts import n07_mission as mission,artifact_json


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);began=time.perf_counter()
    modules=['scripts.test_n07_mission','scripts.test_n07_trace','scripts.test_n07_seal','scripts.test_n07_replay','scripts.test_n06_launch','scripts.test_n06_replay','scripts.test_n05_replay',
        'scripts.test_passive_rate_quadrature','scripts.test_n05_supported','scripts.test_n05_mission','scripts.test_n04_model',
        'experiments.test_variational_capture','experiments.test_variational_environment','experiments.test_variational_electrical',
        'experiments.test_variational_hybrid','experiments.test_variational_ports']
    def sources():
        return {**mission.sources(),**{name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in ['scripts/n07_qualification.py','scripts/n07_trace.py','scripts/n07_seal.py','scripts/n07_replay.py','simulation/viewer/n06-launch-template.html',*[n.replace('.','/')+'.py' for n in modules]]}}
    before=sources()
    with (output/'tests.log').open('w',encoding='utf-8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(modules))
    report=dict(passed=result.wasSuccessful() and before==sources(),tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
        sources=before,sources_unchanged=before==sources(),elapsed_s=time.perf_counter()-began,
        scope='Focused supported mission, state ownership, force/work, continuation integrity, reference integration and replay tests; not the N16 full regression')
    (output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');print({k:v for k,v in report.items() if k!='sources'},flush=True);return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.output)['passed'] else 1)
