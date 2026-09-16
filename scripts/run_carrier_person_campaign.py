"""Soft-material coupled person/strap trajectories with mesh and solver checks."""
import argparse,hashlib,os,sys,unittest
from pathlib import Path
from dataclasses import replace
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import carrier_person_free_interval as interval,artifact_json,ale_port_checkpoint as checkpoint
from scripts.test_carrier_person_join import model


def case(n,route,method,step):
    m=model(not route);m=replace(m,drive=replace(m.drive,mechanical=replace(m.drive.mechanical,cells=n,flux='directional')))
    if route:m=replace(m,routed_straps=(interval.join.legacy.RoutedStrap((0.,0.,0.),0,(.35,.12,.04),.6,100.,2.,0,.2,.05),))
    y=interval.join.initial(m,person_position=(.4,-.1,0.) if route else (0.,-.5,0.))
    end,report=interval.advance(m,y,.005,duty=.05,method=method,maximum_step=step)
    _,row=interval.join.evaluate(m,end,.05)
    return dict(cells=n,routed=route,method=method,step=step,initial=y.tolist(),final=end.tolist(),report=report,
        body_endpoint=end[m.drive_size:-1].tolist(),carrier_endpoint=end[:24].tolist(),
        current=float(end[m.drive_size-12]),total_mass=row['total_mass'],closure=float(max(abs(row['closure']))),
        strap_loads=row['strap_loads'],routed_straps=row['routed_straps'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    j=interval.join;l=j.legacy
    modules=(interval,j,l,l.b,l.contact,l.routing,l.joint)
    files=[Path(__file__),Path('scripts/test_carrier_person_join.py'),Path('scripts/test_carrier_person_free_interval.py'),*[Path(m.__file__) for m in modules]]
    sources={**checkpoint.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=checkpoint.runtime(),numerical_environment={k:os.environ.get(k) for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS')},
        limits=dict(energy=1e-6,momentum=1e-8,angular_change=1e-5,closure=1e-9,spatial=1e-4,temporal=1e-6),
        scope='5ms EA100N, rho0.2kg/m, zero gravity, 40kg carrier and 70+50kg articulated person. Straight and frictionless sphere-routed straps; both friction ports free. No supported lift or full-stiffness body qualification.')))
    rows=[]
    try:
        for route in (False,True):
            for n,method,step in ((4,'DOP853',.0001),(8,'DOP853',.0001),(16,'DOP853',.0001),(16,'RK45',.00005)):
                row=case(n,route,method,step);rows.append(row)
                (a.output/f'{route}-{n}-{method}.json').write_text(artifact_json.dumps(row));print({k:v for k,v in row.items() if k not in ('initial','final','body_endpoint','carrier_endpoint','routed_straps')},flush=True)
        spatial=max(float(max(abs(np.array(rows[i+1]['body_endpoint']+rows[i+1]['carrier_endpoint'])-np.array(rows[i+2]['body_endpoint']+rows[i+2]['carrier_endpoint'])))) for i in (0,4))
        temporal=max(float(max(abs(np.array(rows[i+2]['final'])-rows[i+3]['final']))) for i in (0,4))
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_carrier_person_join','scripts.test_carrier_person_free_interval','scripts.test_routed_body_strap']))
        checks=dict(energy=max(abs(r['report']['energy_error']) for r in rows)<1e-6,momentum=max(r['report']['momentum_error'] for r in rows)<1e-8,
            angular=max(r['report']['angular_change'] for r in rows)<1e-5,closure=max(r['closure'] for r in rows)<1e-9,spatial=spatial<1e-4,temporal=temporal<1e-6,
            routes_loaded=all(r['routed_straps'][0]['load']>0 for r in rows if r['routed']),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
        result=dict(passed=all(checks.values()),checks=checks,spatial=spatial,temporal=temporal,tests_run=tests.testsRun)
        (a.output/'summary.json').write_text(artifact_json.dumps(result));print(result,flush=True);raise SystemExit(0 if result['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc),completed_cases=len(rows))));raise
