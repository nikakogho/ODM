"""Retained qualification receipt for supported coordinates and stiff intervals."""
import argparse,hashlib,json,time,unittest
from pathlib import Path
from scripts import n05_supported as fixture,n05_stiff_interval as stiff


def sources():
    a=fixture.a
    names=('scripts/n05_supported.py','scripts/n05_stiff_interval.py','scripts/n05_qualification.py','scripts/test_n05_supported.py',
        'scripts/physical_increment_jacobian.py','scripts/passive_rate_quadrature.py','scripts/n05_mission.py','scripts/test_n05_mission.py')
    return {**a.source_manifest(),**{n:hashlib.sha256((a.restart.ROOT/n).read_bytes()).hexdigest() for n in names}}


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);before=sources();began=time.perf_counter()
    with (output/'tests.log').open('w',encoding='utf-8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames([
            'scripts.test_n05_supported','scripts.test_n05_mission','scripts.test_n04_model','experiments.test_variational_electrical',
            'experiments.test_variational_hybrid','experiments.test_variational_ports']))
    summary=dict(tests=result.testsRun,passed=result.wasSuccessful(),failures=len(result.failures),errors=len(result.errors),
        elapsed_s=time.perf_counter()-began,sources=before,sources_unchanged=before==sources(),
        scope='Common RHS refactor, guided equilibrium and bounded stiff-interval parity only; no useful-motion mission yet')
    (output/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print({k:v for k,v in summary.items() if k!='sources'},flush=True)
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();r=run(args.output);raise SystemExit(0 if r['passed'] and r['sources_unchanged'] else 1)
