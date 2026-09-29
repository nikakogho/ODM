"""Source-bound targeted regressions for the selected owned route integration."""
from pathlib import Path
import argparse,hashlib,time,unittest
from scripts import n09_direct_checkpoint as checkpoint,artifact_json

MODULES=('scripts.test_n09_direct_owned_runtime','scripts.test_n09_moving_guide_port','scripts.test_n09_direct_package',
    'scripts.test_n09_direct_checkpoint','scripts.test_n09_drum_clearance','scripts.test_n04_model','experiments.test_variational_ports')

def sources():
    paths=[Path(x.replace('.','/')+'.py') for x in MODULES]+[Path(__file__),Path('scripts/n09_drum_clearance.py')]
    return {**checkpoint.sources(),**{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh test receipt required')
    args.output.mkdir(parents=True);before=sources();start=time.perf_counter()
    with (args.output/'tests.log').open('w',encoding='utf-8') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(MODULES))
    r=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),passed=result.wasSuccessful() and not result.skipped,
        modules=MODULES,sources=before,sources_unchanged=before==sources(),wall_s=time.perf_counter()-start,scope='Targeted ownership, force/energy, old annulus and shaft-port checks; not a full release regression')
    (args.output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8');print({k:v for k,v in r.items() if k!='sources'},flush=True)
    raise SystemExit(0 if r['passed'] and r['sources_unchanged'] else 1)

if __name__=='__main__':main()
