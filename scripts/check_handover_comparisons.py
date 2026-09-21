"""Audit paired short/long and exact/missing-observation handover scenarios."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import handover_prefix_check as audit


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('short','long','fault','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    inputs=(a.short,a.long,a.fault);summaries=[json.loads((d/'summary.json').read_text()) for d in inputs]
    if not all(r['probe_passed'] for r in summaries):p.error('Passing, separately retained scenario receipts required')
    files=[Path(__file__),Path(audit.__file__),Path('scripts/test_handover_prefix_check.py'),*[f for d in inputs for f in d.glob('*.json')]];sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};rows=[]
    for tol in (1e-7,1e-8):
        short,long,fault=[json.loads((d/f'{tol}.json').read_text()) for d in inputs]
        if short['released'] or not long['released'] or fault['released']:raise ValueError('Declared refusal, successful longer window and missing-observation refusal required')
        rows.append(dict(tolerance=tol,window=audit.compare(short,long),missing_observations=audit.compare(fault,long)))
    a.output.mkdir(parents=True)
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_handover_prefix_check'))
    report=dict(passed=tests.wasSuccessful() and all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),cases=rows,tests_run=tests.testsRun,sources=sources,scope='Exact shared physical prefixes, differing observation history/availability. No claim about real sensor reliability or human safety.')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(dict(passed=report['passed'],cases=rows));raise SystemExit(0 if report['passed'] else 1)
