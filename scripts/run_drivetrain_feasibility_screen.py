import argparse,hashlib,itertools,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import drivetrain_feasibility_screen as s

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    q.output.mkdir(parents=True);files=[Path(__file__),Path(s.__file__),Path('scripts/test_drivetrain_feasibility_screen.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};rows=[]
    for mass,radius,acceleration,speed,eff in itertools.product((20.,40.),(.03,.05,.07),(0.,1.,3.),(.1,.5,1.,3.),(.75,.85,.95)):
        p=s.Inputs(carried_mass=mass,radius=radius,acceleration=acceleration,speed=speed,efficiency=eff)
        rows.append(dict(inputs=vars(p),ratio_interval=s.ratio_interval(p),candidates=[s.evaluate(p,r) for r in (16.,20.,25.,30.,40.)]))
    with (q.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_drivetrain_feasibility_screen'))
    report=dict(tests_passed=tests.wasSuccessful(),tests_run=tests.testsRun,sources=sources,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),cases=rows,scope='Necessary quasi-static electrical/torque sizing at provisional resistance and efficiency. No measured thermal, inverter current convention, transient, gearbox availability, safety or purchase approval.')
    (q.output/'summary.json').write_text(json.dumps(report,indent=2));print(dict(tests_passed=tests.wasSuccessful(),cases=len(rows),example=s.evaluate(s.Inputs(),25.),interval=s.ratio_interval(s.Inputs())))
    raise SystemExit(0 if report['tests_passed'] and report['sources_unchanged'] else 1)
