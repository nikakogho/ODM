"""Evidence for unpromoted experiments, explicitly separate from regression."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.scripts.run_regression import manifest

parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
if a.output.exists():parser.error('Refusing overwrite')
def sources():return dict(repository=manifest(),experiments={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('work').rglob('*.py')})
before=sources();a.output.mkdir(parents=True)
suite=unittest.defaultTestLoader.loadTestsFromNames(['work.test_r09_closed_reel_independent','work.test_r09_moving_carrier','work.test_r14_closed_material_drive','work.test_r09_compiled','work.test_r14_closed_material_brake','work.test_r14_closed_environment','work.test_r11_self_contact','work.test_r11_fixed_contact_fixture','work.test_r11_material_contact','work.test_r09_centered_transport','work.test_r09_energy_transport','work.test_r11_hard_contact','work.test_r17_cable_air'])
suite.addTests(unittest.defaultTestLoader.loadTestsFromNames(['work.material_runtime.test_controller','work.material_runtime.test_contract']))
with (a.output/'tests.log').open('w') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
            sources_unchanged=before==sources(),source_manifest=before,promoted=False)
report['passed']=result.wasSuccessful() and report['sources_unchanged']
(a.output/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='source_manifest'})
raise SystemExit(0 if report['passed'] else 1)
