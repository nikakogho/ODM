"""Save a declared dependency-focused regression without claiming full coverage."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import time
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.scripts.run_regression import manifest as sources


def test_ids(suite):
    return [name for item in suite for name in (test_ids(item) if isinstance(item,unittest.TestSuite) else [item.id()])]


class TrackingResult(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.executed_ids=[]
    def startTest(self,test):
        self.executed_ids.append(test.id()); super().startTest(test)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True); parser.add_argument('modules',nargs='+')
    args=parser.parse_args(); before=sources(); stream=io.StringIO(); start=time.perf_counter()
    suite=unittest.defaultTestLoader.loadTestsFromNames(args.modules)
    expected=test_ids(suite)
    result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=TrackingResult).run(suite)
    exact=sorted(expected)==sorted(result.executed_ids) and len(set(result.executed_ids))==len(result.executed_ids)
    report={'coverage':'declared modules only, not full repository','modules':args.modules,'tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),
        'passed':result.wasSuccessful() and bool(expected) and exact and before==sources(),'sources_unchanged':before==sources(),'sources':before,
        'source_scope':'src/**/*.py, tests/**/*.py, scripts/**/*.py, scenarios/*.json','test_id_coverage_exact':exact,
        'expected_ids':expected,'executed_ids':result.executed_ids,
        'elapsed_s':time.perf_counter()-start,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'tests.log').write_text(stream.getvalue(),encoding='utf-8')
    (args.output/'tests.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('sources','modules','expected_ids','executed_ids')}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
