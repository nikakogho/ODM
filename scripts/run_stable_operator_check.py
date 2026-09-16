"""Fresh arithmetic-candidate comparison to source-verified stiff reference rows."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import stable_material_operator as stable,ideal_supported_inventory as f,ale_port_checkpoint as cp,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);reference=Path('work/r13-ideal-supported-inventory-v3');manifest=json.loads((reference/'manifest.json').read_text())
    files=[Path(__file__),Path(stable.__file__),Path(stable.inventory_kernel.__file__),Path(f.__file__),Path('scripts/test_stable_material_operator.py')]
    sources={**cp.sources(),**{str(x.resolve()):hashlib.sha256(x.read_bytes()).hexdigest() for x in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=cp.runtime(),limits=dict(state=1e-7,energy=1e-6),scope='Arithmetic parity only; does not relabel the failed reference movement gate')))
    try:
        if not all(hashlib.sha256(Path(x).read_bytes()).hexdigest()==v for x,v in manifest['sources'].items()):raise ValueError('Reference source identity changed')
        fast,advance=stable.adapters();m,y,duty,_=f.initial(8);begin=time.perf_counter();fast.evaluate(m,y,duty,(1000.,0.));warmup=time.perf_counter()-begin;rows=[]
        for n in (8,16):
            for mode in ('hold','powered'):
                m,y,duty,_=f.initial(n);end,report=advance(m,y,.001,clutch=True,caps=(1000.,0.),duty=duty-(.01 if mode=='powered' else 0.),maximum_step=2e-5,method='Radau')
                path=reference/f'{mode}-{n}-Radau.json';old=json.loads(path.read_text());row=dict(cells=n,mode=mode,report=report,final=end.tolist(),reference_hash=hashlib.sha256(path.read_bytes()).hexdigest(),difference=float(max(abs(end-old['final']))),reference_calls=old['calls'],reference_wall_s=old['wall_s'])
                rows.append(row);(a.output/f'{mode}-{n}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k!='final'},flush=True)
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_stable_material_operator'))
        checks=dict(state=max(r['difference'] for r in rows)<1e-7,energy=max(abs(r['report']['energy_error']) for r in rows)<1e-6,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(x).read_bytes()).hexdigest()==v for x,v in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,warmup_s=warmup,maximum_difference=max(r['difference'] for r in rows),tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc))));raise
