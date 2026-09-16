"""Source-frozen algebraic rotating material-port qualification."""
import argparse,hashlib,json,platform,sys,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import carrier_material_port as p,ale_flux_reel as reel

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    args.output.mkdir(parents=True);files=[Path(__file__),Path(p.__file__),Path(p.reference.__file__),Path(reel.__file__),Path(reel.f.__file__),Path(reel.storage.__file__),Path('scripts/test_carrier_material_port.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};(args.output/'manifest.json').write_text(json.dumps(sources,indent=2));began=time.perf_counter()
    with (args.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_carrier_material_port'))
    unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items());report=dict(passed=tests.wasSuccessful() and unchanged,tests_run=tests.testsRun,failures=len(tests.failures),errors=len(tests.errors),skips=len(tests.skipped),sources_unchanged=unchanged,python=platform.python_version(),elapsed_s=time.perf_counter()-began,scope='Rotating open-inventory algebra only: 30 seeded conservation derivatives, 20 closed-reference inventory comparisons, signed-flow translation recovery, invalid-input rejection. No coupled trajectory.')
    (args.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
