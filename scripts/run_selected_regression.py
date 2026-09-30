"""Source-frozen, explicitly selected regression checkpoint, not a full suite."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import sys
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def sources(additional=()):
    files=list(Path('scripts').glob('*.py'))+list(Path('experiments').glob('*.py'))+list(Path('simulation/src/odm_sim').rglob('*.py'))+list(Path('simulation/tests').glob('*.py'))
    files += [Path('work/material_runtime/controller.py'),Path('work/r11_self_contact.py')]
    files += [Path('simulation/configs/component-layout-example.json')]
    files += [Path('simulation/configs/pfs47-catalogue-screen.json')]
    files += [Path('simulation/configs/vertical-hold-bounds.json')]
    files += [Path('work/r30-curved-motion-campaign-v1/motion-8-0.2.json')]
    files += [Path('work/r30-receiver-design-v1/design.json'),Path('work/r24-person-receiver-stop-v1/16-1e-08.json')]
    files += [Path('work/r30-initial-parameter-checks-v4')/name for name in ('tilted_equipment_compact-design.json','tilted_equipment_compact-initial.json')]
    files += [Path(name) for name in additional]
    return {str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(files)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--tests',nargs='+',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--additional-sources',nargs='*',default=[],help='Explicit extra helper/input files used by the selected tests')
    args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    if len(set(args.tests))!=len(args.tests) or any(not re.fullmatch(r'(scripts|experiments|simulation\.tests)\.test_[a-z0-9_]+',name) for name in args.tests):
        parser.error('Unique explicit repository test modules required')
    manifest=sources(args.additional_sources);start=time.perf_counter();args.output.mkdir(parents=True)
    suite=unittest.defaultTestLoader.loadTestsFromNames(args.tests)
    with (args.output/'tests.log').open('w',encoding='utf-8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    report=dict(tests=args.tests,tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),expected_failures=len(result.expectedFailures),unexpected_successes=len(result.unexpectedSuccesses),sources_unchanged=manifest==sources(args.additional_sources),source_manifest=manifest,additional_sources=args.additional_sources,elapsed_s=time.perf_counter()-start,python=platform.python_version(),environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},scope='Only the explicitly named test modules; not a complete regression or physical qualification.')
    report['passed']=result.wasSuccessful() and result.testsRun>0 and not result.skipped and not result.expectedFailures and report['sources_unchanged']
    (args.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in report.items() if k!='source_manifest'})
    raise SystemExit(0 if report['passed'] else 1)
