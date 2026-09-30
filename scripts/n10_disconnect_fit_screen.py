"""Catalogue tooth-clutch consequences for the actual N09 package envelope.

Necessary gap/mass/inertia/power accounting only; no fabricated adapter or rating.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path


def assess(config,package,owned):
    part=config['candidates'][0];dim=config['drawing_dimensions_mm'];rows=package['package']['components']
    if part['name']!='Ogura MZ16D' or package['active_side']!='left':raise ValueError('Declared catalogue and package required')
    get=lambda name:next(r for r in rows if r['name']==name)
    drum=get('left_drum');limiter=get('left_limiter');old=get('left_hub_bearings_disconnect')
    if any(r['rotation']!=[[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]] for r in (drum,limiter,old)):
        raise ValueError('Axis-aligned package gap scope required')
    if any(r['center_m'][0]!=drum['center_m'][0] or r['center_m'][2]!=drum['center_m'][2] for r in (limiter,old)):
        raise ValueError('Coaxial package gap scope required')
    gap=limiter['center_m'][1]-limiter['dimensions_m'][1]/2-(drum['center_m'][1]+drum['dimensions_m'][1]/2)
    axial=(dim['L']+dim['P']+dim['Q'])*.001
    old_mass=sum(get(side+'_hub_bearings_disconnect')['mass_kg'] for side in ('left','right'))
    equipment=owned['equipment_mass_kg']
    # Latest route is a single layer around barrel OUTER surface + rope radius.
    geometry=package['package']['drum'];radius=geometry['core_radius_m']+geometry['barrel_wall_m']+geometry['rope_diameter_m']/2
    omega=13./radius;old_j=package['rotors']['output_interface_J_kg_m2'];armature=part['armature_J_kg_m2']
    return dict(catalogue=part['name'],bare_package_gap_m=gap,catalogue_P_L_Q_span_m=axial,
        minimum_added_axial_room_m=max(0.,axial-gap),old_allocated_length_m=old['dimensions_m'][1],
        bare_axial_drop_in=axial<=gap,body_diameter_m=dim['A']*.001,
        asymmetric_torque_arm_radial_extent_m=dim['E']*.001,
        equipment_mass_lower_bound_kg=equipment-old_mass+2*part['mass_kg'],
        equipment_mass_retaining_old_support_allowance_kg=equipment+2*part['mass_kg'],
        total_coil_W=2*part['coil_W'],coil_energy_60s_J=2*part['coil_W']*60.,
        radius_m=radius,line_speed_m_s=13.,output_rpm=omega*60/(2*math.pi),
        allowable_speed_pass=omega*60/(2*math.pi)<=part['maximum_rpm'],
        armature_only_incremental_launch_energy_J=.5*(armature-old_j)*omega**2,
        retained_support_inertia_incremental_launch_energy_J=.5*armature*omega**2,
        upstream_rotor_addition_kg_m2=part['rotor_J_kg_m2'],
        selected=False,hardware_ready=False,
        scope='Local necessary fit and consequence screen. Mass scenario is not an upper bound; supports, adapters, synchronizer and power supply remain unresolved. Spin energy at a point is not full launch work.')


def run(output):
    if output.exists():raise ValueError('Fresh output required')
    inputs=[Path('simulation/configs/n10-ogura-disconnect-comparator.json'),Path('work/n09-swivel-owned-package-v3/input.json'),Path('work/n09-swivel-owned-package-v3/summary.json')]
    result=assess(*(json.loads(p.read_bytes()) for p in inputs))
    result['source_manifest']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (*inputs,Path(__file__))}
    output.mkdir(parents=True);(output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='source_manifest'});return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
