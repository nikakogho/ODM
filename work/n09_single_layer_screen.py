"""Conditional wider single-layer candidate; no integrated dynamics credit."""
from dataclasses import asdict
from pathlib import Path
import hashlib,json,unittest
import numpy as np
from scripts import n09_single_layer_route as routing,n03_package as package


def main():
    out=Path('work/n09-single-layer-screen-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir()
    with (out/'tests.log').open('w',encoding='utf-8') as log:
        tested=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_n09_single_layer_route'))
    if not tested.wasSuccessful() or tested.skipped:raise RuntimeError('Geometry tests failed')
    r=routing.Route();rows=[r.at_external(float(L),1630.) for L in np.linspace(.6,16.,155)]
    old=package.reference();new=package.reference();new['drum']['width_m']=r.width;new=package.derived(new)
    # Derived drum mass only: existing component positions deliberately are NOT
    # called a clearance-valid or re-inventoried layout for the widened drum.
    result=dict(inputs=asdict(r),tests=tested.testsRun,capacity_m=r.capacity,reserve_m=r.reserve,
        drum_mass_each_kg={'previous':old['drum']['hardware_mass_kg'],'candidate':new['drum']['hardware_mass_kg']},
        effective_radius_range_m=[min(x['effective_radius_m'] for x in rows),max(x['effective_radius_m'] for x in rows)],
        maximum_guide_axial_force_N=max(abs(x['guide_force_N'][1]) for x in rows),
        maximum_carriage_torque_abs_Nm=max(abs(x['carriage_drive_torque_Nm']) for x in rows),
        maximum_interior_traverse_speed_at_17m_s=max(abs(x['guide_axial_per_external_length'])*17 for x in rows),
        rows=rows,hardware_qualified=False,dynamic_qualification=False,
        source_hashes={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,routing.__file__)},
        scope='Wider one-layer alternative avoids layer crossovers over .6--16 m external rope. Includes exact point-guide inventory and carriage work, not finite guide arcs/compliance/inertia, drum termination strength, clearance, cost or hardware ratings.')
    (out/'summary.json').write_text(json.dumps(result,separators=(',',':'),allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k not in ('rows','source_hashes')},flush=True)


if __name__=='__main__':main()
