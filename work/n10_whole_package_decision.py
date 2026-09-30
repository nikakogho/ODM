"""Whole-package admission screen, not a new component qualification.

Loads are necessary algebraic coordinates. Equal two-line sharing is not a
controller result. The current incomplete package is retained as a heavy
simulation reference, not selected as a cheap or wearable manufactured design.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scripts import n03_package as package, mass_properties as mp, artifact_json

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT/'work/n10-disconnect-package-v2/candidate.json'
GEOMETRY = ROOT/'work/n09-swivel-owned-package-v3/input.json'


def loads(equipment, person, angle, lines, acceleration=0., radius=.0455):
    if (not all(math.isfinite(v) for v in (equipment, person, angle, acceleration, radius))
            or min(equipment, person, radius)<=0 or not 0<=angle<90 or lines not in (1,2)
            or type(lines) is not int or acceleration<0):
        raise ValueError('Explicit positive masses, radius and admissible load coordinate required')
    tension=(person+equipment)*(9.81+acceleration)/(lines*math.cos(math.radians(angle)))
    torque=tension*radius
    return dict(person_kg=person,angle_deg=angle,lines=lines,acceleration_m_s2=acceleration,
        line_force_N=tension,drum_torque_Nm=torque,
        within_ideal_command_120Nm=torque<=120.,within_gear_142Nm=torque<=142.,
        within_clutch_static_160Nm=torque<=160.,within_brake_proxy_145Nm=torque<=145.)


def assess(doc, geometry):
    audited=package.audit(doc);mass=audited['total_installed_kg'];p=geometry['person']
    rows=doc['components'];groups={}
    for r in rows: groups[r['group']]=groups.get(r['group'],0.)+r['mass_kg']
    radius=doc['drum']['core_radius_m']+doc['drum']['barrel_wall_m']+doc['drum']['rope_diameter_m']/2
    human=mp.Component(p['mass_kg'],tuple(p['center_assembly_m']),tuple(map(tuple,mp.box_inertia(p['mass_kg'],p['dimensions_m']))))
    parts=[mp.Component(r['mass_kg'],tuple(r['center_m']),tuple(map(tuple,mp.box_inertia(r['mass_kg'],r['dimensions_m']))),tuple(map(tuple,r['rotation']))) for r in rows]
    total=mp.combine([human,*parts])
    # Takeoff is not the final outgoing guide; retain both as distinct points.
    guide=np.array(geometry['rolling_guide']['center_assembly_m'])
    takeoff=np.array(geometry['outlet_assembly_m']);com=np.array(total.center_m)
    gravity=np.array([0.,-9.81,0.]);weight=total.mass_kg*gravity
    support=[]
    for name,point in (('drum_takeoff',takeoff),('guide_center_proxy',guide)):
        moment=np.cross(com-point,weight)
        support.append(dict(point=name,assembly_m=point.tolist(),upright_gravity_moment_Nm=moment.tolist(),
            required_external_moment_norm_Nm=float(np.linalg.norm(moment)),
            scope='Whole inventoried package COM; outgoing tangent is offset from guide center. Not a free equilibrium or a motion result.'))
    coordinates=[loads(mass,person,angle,lines,acceleration,radius) for person in (60.,90.,120.) for angle in (0.,30.,45.,60.) for lines in (1,2) for acceleration in (0.,.5,1.)]
    demand=loads(mass,120.,0.,1,.5,radius)
    at_rest=(120.+mass)*9.81*radius
    maximum_angle=math.degrees(math.acos(min(1.,(120.+mass)*(9.81+.5)*radius/120.)))
    unpriced=[r['name'] for r in rows if r.get('price') is None]
    return dict(scope=__doc__,equipment_kg=mass,combined_mass_kg=mass+p['mass_kg'],
        mass_by_group_kg=groups,initial_gas_kg=groups.get('pneumatic_gas',0.),
        envelope_m=audited['envelope_dimensions_m'],combined_center_assembly_m=list(total.center_m),
        upright_support_coordinates=support,load_coordinates=coordinates,
        reference_coordinate=demand,ideal_120Nm_angle_ceiling_deg_at_0_5_m_s2=maximum_angle,
        single_line_static_Nm=at_rest,provisional_40kg_target_met=mass<=40.,
        unpriced_components=unpriced,cheapness_established=False,complete_package=False,
        reference_retained_for_reduced_simulation=all(demand[k] for k in ('within_ideal_command_120Nm','within_gear_142Nm','within_clutch_static_160Nm','within_brake_proxy_145Nm')),
        design_selected_for_build=False,free_upright_equilibrium_established=False,
        hardware_qualified=False,
        decisions=[
            'Retain this exact heavy inventory as a diagnostic reference; do not describe it as a practical build selection.',
            'Keep the 120 kg person fixed. The 40 kg equipment target stays unmet, not silently raised.',
            'Use nominal vertical launch/0.5 m retrieve/stop as a reduced best-case screen; retain angle and loss-of-sharing failures.',
            'Do not invent a lighter custom brake or clutch from an allocated mass.',
            'Free-body attitude and harness geometry must be simulated; no hidden balancing brace.',
            'Existing heavier electrical-brake comparators are not promoted; finite pressure/thermal work stops after current seal.'
        ])


def run(output):
    if output.exists(): raise ValueError('Fresh decision output required')
    paths=(PACKAGE,GEOMETRY,Path(__file__),Path(package.__file__),Path(mp.__file__))
    manifest={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=assess(json.loads(PACKAGE.read_bytes()),json.loads(GEOMETRY.read_bytes()))
    result.update(source_manifest=manifest,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in manifest.items()))
    output.mkdir(parents=True)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('equipment_kg','combined_mass_kg','initial_gas_kg','envelope_m','reference_coordinate','ideal_120Nm_angle_ceiling_deg_at_0_5_m_s2','reference_retained_for_reduced_simulation','sources_unchanged')})
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
