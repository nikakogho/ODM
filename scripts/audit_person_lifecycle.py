"""Cross-campaign clock/state/energy/provenance audit of the ideal-anchor chain."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import person_lifecycle_chain as chain,supported_carrier_person as fixture
from scripts import carrier_person_backend as backend,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    folders=[Path('work')/name for name in ('r24-person-controlled-stop-v1','r06-person-stopped-brake-ramp-v1','r06-person-braked-unload-v1','r06-person-isolated-hold-v1')]
    files=[Path(__file__),Path(chain.__file__),Path('scripts/test_person_lifecycle_chain.py'),*[file for folder in folders for file in folder.glob('*.json')],Path(fixture.__file__),Path(backend.__file__),Path(backend.inventory.__file__),Path(backend.inventory.k.__file__),Path(backend.person.__file__),Path(backend.join.__file__),Path(backend.join.legacy.__file__),Path(backend.join.legacy.b.__file__)]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};a.output.mkdir(parents=True);rows=[];evaluate=backend.evaluator();links=[]
    for parent,child in zip(folders,folders[1:]):
        manifest=json.loads((child/'manifest.json').read_text())['sources']
        for path in parent.glob('*.json'):
            links.append(manifest.get(str(path.resolve()))==hashlib.sha256(path.read_bytes()).hexdigest())
    for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8)):
        cases=[json.loads((folder/f'{n}-{tol}.json').read_text()) for folder in folders];audit=chain.audit(*cases);model,initial,_,_=fixture.initial(n)
        if list(initial)!=cases[0]['samples'][0]:raise ValueError('Original fixture changed')
        energy=evaluate(model,initial)[1]['accounted'];errors=[]
        stop_defect=sum(r['report']['numerical_defect'] for r in cases[0]['rows'])
        ends=[(cases[0]['samples'][-1],stop_defect,0.),*[(c['final'],c['numerical_defect'],c['projection_work']) for c in cases[1:]]]
        for physical,defect,projection in ends:errors.append(float(evaluate(model,physical)[1]['accounted']+defect-projection-energy))
        rows.append(dict(cells=n,tolerance=tol,audit=audit,original_energy_errors_J=errors))
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_person_lifecycle_chain'))
    checks=dict(parents_passed=all(json.loads((folder/'summary.json').read_text())['passed'] is True for folder in folders),parent_artifact_hash_links=all(links),boundaries=all(r['audit']['passed'] for r in rows),original_energy=max(abs(e) for r in rows for e in r['original_energy_errors_J'])<1e-6,tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,cases=rows,linked_parent_files=len(links),sources=sources,tests_run=tests.testsRun,scope='Continuous recorded 0.932s ideal-anchor rise/stop/application/unload/guard/isolation/short hold; no launch, finite receiver, real sensing or long-duration support qualification.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result));print(dict(passed=result['passed'],checks=checks,cases=rows));raise SystemExit(0 if result['passed'] else 1)
