"""Necessary catalogue compatibility bounds, not a replacement mission solve."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def positive(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError('Finite positive physical input required')
    return value


def assess(part, *, radius_m, speed_m_s, required_torque_Nm=120.,
           old_interface_mass_kg=.75, old_interface_J_kg_m2=.00075):
    for value in (radius_m, speed_m_s, required_torque_Nm,
                  old_interface_mass_kg, old_interface_J_kg_m2):
        positive(value)
    for key in ('torque_Nm','static_torque_Nm','mass_kg','rotor_J_kg_m2',
                'armature_J_kg_m2','maximum_rpm','coil_W','attraction_s','release_s'):
        positive(part[key])
    if part['kind'] not in ('friction','tooth'):
        raise ValueError('Declared clutch type required')
    omega = speed_m_s/radius_m
    rpm = omega*60/(2*math.pi)
    optimistic_J = min(part['rotor_J_kg_m2'], part['armature_J_kg_m2'])
    checks = dict(torque=part['torque_Nm'] >= required_torque_Nm,
                  speed=rpm <= part['maximum_rpm'],
                  allocated_interface_mass=part['mass_kg'] <= old_interface_mass_kg,
                  allocated_output_inertia=optimistic_J <= old_interface_J_kg_m2)
    return dict(name=part['name'],radius_m=radius_m,speed_m_s=speed_m_s,
                required_torque_Nm=required_torque_Nm,rpm=rpm,
                optimistic_retained_J_kg_m2=optimistic_J,
                rotating_half_energy_J=.5*optimistic_J*omega**2,
                incremental_energy_vs_old_interface_J=.5*(optimistic_J-old_interface_J_kg_m2)*omega**2,
                minimum_extra_two_drive_mass_kg=2*max(0.,part['mass_kg']-old_interface_mass_kg),
                maximum_line_speed_m_s=part['maximum_rpm']*2*math.pi/60*radius_m,
                checks=checks,drop_in_compatible=all(checks.values()),
                full_design_feasibility_established=False)


def run(config,output):
    if output.exists():raise ValueError('Fresh output required')
    raw=config.read_bytes();data=json.loads(raw)
    if data['schema']!='n10-disconnect-comparators-v1':raise ValueError('Unknown comparator schema')
    # Deliberately separate scenario points, not one changing-radius trajectory.
    rows=[assess(p,radius_m=r,speed_m_s=v) for p in data['candidates']
          for r in (.04,.05695392875,.075) for v in (13.,15.)]
    report=dict(rows=rows,cases=len(rows),drop_in_candidates=sum(r['drop_in_compatible'] for r in rows),
        source_manifest={str(config):hashlib.sha256(raw).hexdigest(),
                         str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        scope='Necessary pointwise screens only. Incremental rotor energy is not total launch work; mass is a lower bound excluding replacement supports. No runtime parameters changed.',
        baseline=dict(interface_mass_kg=.75,output_interface_J_kg_m2=.00075,torque_Nm=120.),
        limitations=data['limitations'])
    output.mkdir(parents=True)
    (output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print({k:v for k,v in report.items() if k not in ('rows','source_manifest','limitations')})
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=Path('simulation/configs/n10-disconnect-comparators.json'));p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.config,a.output)
