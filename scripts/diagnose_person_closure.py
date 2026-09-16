"""Retain the failed all-evaluations gate; inspect actual saved closure."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import cable_geometry_monitor as monitor,supported_carrier_person as fixture


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);files=[a.input/f'{n}-{tol}.json' for n,tol in ((8,1e-7),(16,1e-7),(16,1e-8))]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in [Path(__file__),Path(monitor.__file__),Path(fixture.__file__),*files]}
    rows=[]
    for f in files:
        case=json.loads(f.read_text());m,_,_,_=fixture.initial(case['cells']);mech=m.drive.mechanical
        saved=max(float(np.max(abs(monitor.error(mech,y)))) for y in case['samples'])
        y=np.array(case['samples'][0]);probe=y.copy();probe[0]+=1e-6
        rows.append(dict(case=f.name,saved_state_maximum_m=saved,all_rhs_evaluations_maximum_m=case['maximum']['closure'],
                         deliberately_perturbed_probe_m=float(np.max(abs(monitor.error(mech,probe))))))
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_cable_geometry_monitor'))
    result=dict(passed=all(r['saved_state_maximum_m']<1e-9 and r['all_rhs_evaluations_maximum_m']>1e-7 for r in rows) and tests.wasSuccessful(),
                rows=rows,tests_run=tests.testsRun,sources=sources,scope='Diagnosis only: saved states close, finite-difference probes intentionally do not. Original campaign remains failed; accepted-step monitoring still required.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2));print(result)
    raise SystemExit(0 if result['passed'] else 1)
