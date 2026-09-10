import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def sources():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('experiments').glob('*.py')}


parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
if a.output.exists():parser.error('Refusing overwrite')
a.output.mkdir(parents=True);before=sources()
suite=unittest.defaultTestLoader.loadTestsFromNames(['experiments.test_variational_winding','experiments.test_variational_midpoint','experiments.test_variational_ports','experiments.test_variational_articulation','experiments.test_variational_electrical'])
suite.addTests(unittest.defaultTestLoader.loadTestsFromName('experiments.test_variational_compiled'))
suite.addTests(unittest.defaultTestLoader.loadTestsFromName('experiments.test_variational_hybrid'))
suite.addTests(unittest.defaultTestLoader.loadTestsFromName('experiments.test_variational_environment'))
suite.addTests(unittest.defaultTestLoader.loadTestsFromName('experiments.test_variational_harness'))
suite.addTests(unittest.defaultTestLoader.loadTestsFromName('experiments.test_variational_capture'))
with (a.output/'tests.log').open('w') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),sources_unchanged=before==sources(),source_manifest=before)
report['passed']=result.wasSuccessful() and report['sources_unchanged']
(a.output/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='source_manifest'})
raise SystemExit(0 if report['passed'] else 1)
