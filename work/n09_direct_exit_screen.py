from pathlib import Path
from dataclasses import asdict
import hashlib,time,unittest
import numpy as np
from scripts import n09_direct_exit_route as d,n09_single_layer_route as s,n09_finite_redirect as f,artifact_json


def main():
    out=Path('work/n09-direct-exit-screen-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();start=time.perf_counter()
    with (out/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_n09_direct_exit_route'))
    if not tests.wasSuccessful() or tests.skipped:raise RuntimeError('Direct route regression failed')
    route=s.Route();rows=[d.geometry(route,x,tension=1630.) for x in np.linspace(.6,16.,101)]
    centres=np.array([r['guide_center'] for r in rows]);first=rows[0]
    report=dict(scope=d.__doc__,route=asdict(route),rows=rows,tests=tests.testsRun,tests_passed=True,
        centre_travel_xyz_m=np.ptp(centres,axis=0),guide_axis=first['guide_axis'],
        internal_length_m=first['internal_m'],wound_range_m=[min(r['wound_m'] for r in rows),max(r['wound_m'] for r in rows)],
        carriage_axial_force_N=first['carriage_axial_force_N'],guide_resultant_N=float(np.linalg.norm(first['guide_force_N'])),
        drive_torque_Nm=first['drive_torque_Nm'],material_radius_m=first['material_radius_m'],vertical_effective_radius_m=first['vertical_effective_radius_m'],
        carriage_speed_at_17_m_s_material_m_s=17.*route.k/route.helix_radius,
        physical_route_qualified=False,integrated=False,
        decision='Select direct axial exit for the next single-layer integration candidate. It removes the unnecessary fixed nearby outlet and finite-guide swivel, while retaining explicit carriage force/work and its unresolved mass/inertia/losses.',
        remaining=['Real straight rail, phased traverse drive and load path','Carriage and stored-helix mass/inertia in shared state','Package relocation, guards and clearance',
            'Contact, slack, derailment and off-axis motion','Same-store launch and complete lifecycle','Mass/cost/strength/rope-rating feasibility'],
        sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(d.__file__),Path(s.__file__),Path(f.__file__),Path('scripts/test_n09_direct_exit_route.py'))},wall_s=time.perf_counter()-start)
    (out/'summary.json').write_text(artifact_json.dumps(report));print({k:v for k,v in report.items() if k not in ('rows','sources')})


if __name__=='__main__':main()
