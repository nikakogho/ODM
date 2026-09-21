"""Explain a retained source-set mismatch without relabeling a failed receipt."""
import argparse, ast, hashlib, json
from pathlib import Path


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    runner=Path('scripts/run_rotating_regression.py');r=json.loads(a.input.read_text());before=r['source_manifest']
    if before.get(str(runner))!=hashlib.sha256(runner.read_bytes()).hexdigest():p.error('Original manifest discovery implementation must be unchanged')
    function=next(n for n in ast.parse(runner.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='sources')
    namespace=dict(Path=Path,hashlib=hashlib)
    exec(compile(ast.Module(body=[function],type_ignores=[]),str(runner),'exec'),namespace)
    after=namespace['sources']();removed=sorted(set(before)-set(after));added=sorted(set(after)-set(before));changed=sorted(f for f in set(before)&set(after) if before[f]!=after[f])
    report=dict(original_receipt_passed=r['passed'],original_test_counts={k:r[k] for k in ('tests_run','failures','errors','skips')},added=added,removed=removed,changed=changed,original_sources_unchanged=not removed and not changed,only_expected_postprocessing_addition=added==[str(Path('scripts/plot_finite_load_transfer.py'))] and not removed and not changed,scope='Retained failed source-set receipt is not relabeled. This diagnostic explains the current source-set difference only; it is not a second test execution or clean full-suite receipt.',sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (Path(__file__),a.input,runner,*map(Path,added))})
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(report)
    raise SystemExit(0 if report['only_expected_postprocessing_addition'] else 1)
