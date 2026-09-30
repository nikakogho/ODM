"""Bounded output-brake comparator, not a replacement package or purchase choice."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from work import n10_launch_screen_audit as inventory

ROOT=Path(__file__).resolve().parents[1]
SOURCES=ROOT/'work/n10-electromagnetic-brake-sources-v1'
PARTS=(dict(size='07N',torque_Nm=100.,manual_mass_kg=10.5,catalogue_mass_kg=10.,flange_mass_kg=2.1,rotor_J_kg_m2=.00157,coil_W=65.),
       dict(size='08N',torque_Nm=150.,manual_mass_kg=16.8,catalogue_mass_kg=16.,flange_mass_kg=2.7,rotor_J_kg_m2=.00592,coil_W=75.),
       dict(size='09N',torque_Nm=250.,manual_mass_kg=26.5,catalogue_mass_kg=26.,flange_mass_kg=3.7,rotor_J_kg_m2=.00738,coil_W=80.))


def assess(doc):
    old=inventory.snapshot(doc)
    removed={k:v for k,v in old['mass_by_group_kg'].items() if k in ('disc','caliper','release','pneumatic_gas')}
    if set(removed)!={'disc','caliper','release','pneumatic_gas'}:raise ValueError('Explicit old brake/air inventory required')
    r=old['radius_m']; rows=[]
    for p in PARTS:
        bare=old['equipment_snapshot_kg']-sum(removed.values())+2*p['manual_mass_kg']
        new=bare+2*p['flange_mass_kg']
        for angle in (0.,30.,45.,60.):
            torque=(120.+new)*9.81*r/math.cos(math.radians(angle))
            rows.append(dict(**p,angle_deg=angle,equipment_with_two_catalogue_flanges_kg=new,
                bare_equipment_subtotal_kg=bare,mass_change_kg=new-old['equipment_snapshot_kg'],
                static_one_line_torque_Nm=torque,catalogue_K2_static_screen=p['torque_Nm']>=2*torque,
                rotating_inertia_change_per_side_kg_m2=p['rotor_J_kg_m2']-doc['drum']['disc_spin_inertia_kg_m2'],
                concurrent_13m_s_kinetic_change_J=.5*(p['rotor_J_kg_m2']-doc['drum']['disc_spin_inertia_kg_m2'])*(13/r)**2,
                two_release_coils_W=2*p['coil_W'],mass_reduction=new<old['equipment_snapshot_kg'],
                rating_validated=False,price=None))
    return dict(original_equipment_kg=old['equipment_snapshot_kg'],removed_groups_kg=removed,rows=rows,
        decision='These three output-shaft N-family candidates do not reduce mass; no replacement selected.',
        scope=__doc__,hardware_qualified=False,
        caveats=['Catalogue and manual masses differ; newer N manual masses used, not silently averaged.',
                 'Flanges provide counter friction surfaces, not complete mounts/guards/shaft bearings.',
                 'Brake dynamic torque, switching circuit, thermal work and environment still require qualification.',
                 'No KEB sizing factor imposed on other manufacturers; this is that catalogue comparator only.',
                 'No cost advantage established; H variants not assigned N-model mass.',
                 'Upstream brake would lose the independent output holding path while disconnect is open.'])


def run(output):
    if output.exists():raise ValueError('Fresh comparator output required')
    files=[Path(__file__),Path(inventory.__file__),inventory.PACKAGE,SOURCES/'catalogue.pdf',SOURCES/'manual.pdf']
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    result=assess(json.loads(inventory.PACKAGE.read_bytes()))
    result.update(source_manifest=before,sources_unchanged=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items()))
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print(result['decision'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
