"""Source-bound scenario sweep of necessary market-capacity conditions."""
import argparse,hashlib,itertools,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import market_capacity_screen as screen


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True)
    files=[Path(__file__),Path(screen.__file__),Path('scripts/test_market_capacity_screen.py'),Path('docs/r31-market-screen-2026-09-16.md')]
    sources={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    rows=[]
    for (name,mass,torque),radius,acceleration,lines,angle,efficiency,tolerance in itertools.product(
        [('PLF80-90',4.5,142.),('PLF120',8.8,280.)],[.04,.055,.07,.085],[0.,1.,2.],[1,2],[0.,30.,60.],[.85,.96],[0.,.1,.2]):
        r=screen.assess(screen.Inputs(gearbox_kg=mass,gearbox_duty_torque_Nm=torque,drum_radius_m=radius,
            upward_acceleration_m_s2=acceleration,supported_lines=lines,angle_from_vertical_deg=angle,efficiency=efficiency,limiter_fractional_tolerance=tolerance))
        rows.append(dict(candidate=name,**r))
    (a.output/'cases.json').write_text(json.dumps(rows,indent=2,allow_nan=False))
    with (a.output/'tests.log').open('w') as log:
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_market_capacity_screen'))
    result=dict(passed=tests.wasSuccessful() and all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),
                tests_run=tests.testsRun,cases=len(rows),necessary_condition_passes=sum(r['necessary_conditions_pass'] for r in rows),
                rejection_counts={k:sum(not r['checks'][k] for r in rows) for k in rows[0]['checks']},hardware_ready_count=0,
                sources=sources,scope='Assumed 16kg other kit, two motors/gearboxes/limiters; ideal equal static sharing where two lines active. Not dynamic fall arrest, thermal qualification or final hardware selection.')
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result)
    raise SystemExit(0 if result['passed'] else 1)
