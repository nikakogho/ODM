"""Phase-specific algebra audit; not a new flight solver or package qualification."""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'work/n10-disconnect-package-v2/candidate.json'


def positive(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
        raise ValueError('Finite positive scalar required')
    return float(value)


def slack_ballistic_counterexample(mass=1., equivalent_rotor_mass=1., speed=10., gravity=9.81):
    """Exact massless slack-tether limit after launch, before capacity is reached.

    Rotor pays out at constant speed; projectile follows a vertical parabola.
    Tension is zero, slack is nonnegative, and no work occurs after time zero.
    Initial state preparation is outside this analytical flight interval.
    """
    m, j, v, g = map(positive, (mass, equivalent_rotor_mass, speed, gravity))
    apex_t = v / g
    initial = .5 * (m + j) * v * v
    rows = []
    for i in range(101):
        t = apex_t * i / 100
        height = v*t - .5*g*t*t
        projectile_ke = .5*m*(v-g*t)**2
        rotor_ke = .5*j*v*v
        potential = m*g*height
        rows.append(dict(time_s=t, height_m=height, paid_m=v*t,
                         slack_m=.5*g*t*t, tension_N=0.,
                         energy_J=projectile_ke+rotor_ke+potential))
    old_sum = initial + m*g*rows[-1]['height_m']
    return dict(initial_energy_J=initial, old_peak_sum_J=old_sum,
                old_sum_falsely_rejects=old_sum > initial,
                maximum_energy_error_J=max(abs(r['energy_J']-initial) for r in rows),
                rows=rows, scope=__doc__)


def snapshot(doc, speeds=(13., 15., 20.)):
    components = doc['components']
    names = [r['name'] for r in components]
    if len(set(names)) != len(names):
        raise ValueError('Unique physical component names required')
    masses = {}
    for row in components:
        masses[row['group']] = masses.get(row['group'], 0.) + positive(row['mass_kg'])
    equipment = sum(masses.values())
    geometry = doc['drum']
    radius = (positive(geometry['core_radius_m']) + positive(geometry['barrel_wall_m'])
              + positive(geometry['rope_diameter_m'])/2)
    changes = doc['disconnect_inventory']['changes']
    if sorted(row['side'] for row in changes) != ['left', 'right']:
        raise ValueError('One disconnect inventory per side required')
    clutch = next(row for row in changes if row['side'] == 'left')
    select = lambda group: next(r for r in components if r['group'] == group and r['name'].startswith('left_'))
    # Bare output armature is separate from the retained support allowance.
    terms = dict(drum=positive(geometry['hardware_spin_inertia_kg_m2']),
                 disc=positive(geometry['disc_spin_inertia_kg_m2']),
                 output_armature=positive(clutch['output_inertia_kg_m2']))
    base_j = sum(terms.values())
    projectile = positive(select('projectile')['mass_kg'])
    rope_mass = positive(select('rope')['mass_kg'])
    launch_rows = []
    for speed in speeds:
        speed = positive(speed)
        for support_j in (0., .00075):
            for wound_mass in (0., rope_mass):
                j = base_j + support_j + wound_mass*radius**2
                kinetic = .5*(projectile+j/radius**2)*speed**2
                gravity = projectile*9.81*8.
                launch_rows.append(dict(speed_m_s=speed, wound_rope_kg=wound_mass,
                    support_inertia_hypothesis_kg_m2=support_j,
                    output_inertia_kg_m2=j, concurrent_kinetic_J=kinetic,
                    projectile_8m_potential_J=gravity,
                    separate_peak_max_J=max(kinetic, gravity),
                    invalid_additive_peak_sum_J=kinetic+gravity,
                    kinetic_within_500J=kinetic <= 500.,
                    scope='Hypothetical equal projectile/line speed at this inventory; not predicted launch exit or a mission bound'))
    loads = []
    for person in (60., 90., 120.):
        for angle in (0., 30., 45., 60.):
            for lines in (1, 2):
                # Symmetric sharing is an algebraic coordinate, not a control law.
                static_force = (person+equipment)*9.81/(lines*math.cos(math.radians(angle)))
                accelerating_force = (person+equipment)*(9.81+.5)/(lines*math.cos(math.radians(angle)))
                loads.append(dict(person_kg=person, lines=lines, angle_from_vertical_deg=angle,
                    static_line_N=static_force, static_drum_Nm=static_force*radius,
                    acceleration_0_5_drum_Nm=accelerating_force*radius,
                    ideal_vertical_power_at_0_5_m_s_W=(person+equipment)*9.81*.5,
                    static_within_ideal_120Nm=static_force*radius <= 120.,
                    accelerating_within_142Nm=accelerating_force*radius <= 142.))
    return dict(equipment_snapshot_kg=equipment, mass_by_group_kg=masses,
                provisional_40kg_target_met=equipment <= 40., radius_m=radius,
                known_output_inertia_terms_kg_m2=terms, launch_coordinates=launch_rows,
                supported_algebraic_load_coordinates=loads,
                complete_package=False, launch_feasible=None, hardware_qualified=False,
                omissions=['traverse/guide coupled inertia and payout geometry',
                    'support rotor inertia and residual drag are unmeasured',
                    'finite launcher force/stroke, cable elasticity and slack',
                    'wind, launch recoil, actual capture and keeper',
                    'free body pose, load sharing, gear/brake/clutch dynamic ratings',
                    'unpriced parts, incomplete mounts, guards and thermal hardware'],
                warning='Mass snapshot includes initial gas only; no moving-flow runtime bypass. Earlier N06 package is different.')


def run(output):
    if output.exists():
        raise ValueError('Fresh output required')
    paths = (Path(__file__), PACKAGE)
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result = dict(package=snapshot(json.loads(PACKAGE.read_text(encoding='utf-8'))),
                  counterexample=slack_ballistic_counterexample(), source_manifest=before)
    result['sources_unchanged'] = all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest() == h for p,h in before.items())
    output.mkdir(parents=True)
    (output/'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(dict(mass_kg=result['package']['equipment_snapshot_kg'],
               energy_error_J=result['counterexample']['maximum_energy_error_J'],
               sources_unchanged=result['sources_unchanged']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    run(parser.parse_args().output)
