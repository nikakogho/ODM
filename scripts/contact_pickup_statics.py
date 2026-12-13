"""Initial whole-body wrench screen; no posture, contact, or trajectory solve."""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from simulation.src.odm_sim import e02_engineering_inputs as inputs
from scripts.contact_assisted_screen import ROOT, PACKAGE, source_manifest


def required_contact(com, eyes, anchors, mass, gravity=9.80665):
    com, eyes, anchors = map(lambda x: np.asarray(x, dtype=float), (com, eyes, anchors))
    if com.shape != (3,) or eyes.shape != (2, 3) or anchors.shape != (2, 3) or not all(np.isfinite(x).all() for x in (com, eyes, anchors)) or not math.isfinite(mass) or mass <= 0:
        raise ValueError('Finite mass and two explicit line geometries required')
    delta = anchors-eyes
    length = np.linalg.norm(delta, axis=1)
    if np.any(length <= 0):
        raise ValueError('Positive line length required')
    direction = delta/length[:, None]
    if sum(direction[:, 1]) <= 0 or sum(direction[:, 2]) <= 0:
        raise ValueError('Upward, wallward reference lines required')
    tension = mass*gravity/sum(direction[:, 1])
    forces = tension*direction
    total = sum(forces)
    moment = sum(np.cross(eyes-com, forces))
    normal = float(total[2])
    height = float(moment[0]/normal)
    # Independent equilibrium residue after adding the required normal at dy.
    contact = np.array([0., 0., -normal])
    remainder = moment + np.cross(np.array([0., height, 0.]), contact)
    return dict(each_line_N=float(tension), wall_normal_N=normal,
                contact_height_relative_COM_m=height,
                pitch_residual_Nm=float(remainder[0]),
                remaining_roll_yaw_Nm=[float(remainder[1]), float(remainder[2])],
                foot_region_necessary=-1.10 <= height <= -.40,
                original_pad_reachable=abs(height) <= .60,
                no_vertical_wall_friction_assumed=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('Fresh output required')
    manifest = source_manifest()
    manifest['scripts/contact_pickup_statics.py'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    reference = json.loads((ROOT/'simulation/scenarios/e02_supported_reference.json').read_bytes())
    equipment = math.fsum(r['mass_kg'] for r in json.loads(PACKAGE.read_bytes())['components'])
    d, initial, eyes, _ = inputs.p.prepare_reference(inputs.p.load_inputs(inputs.p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    rows = []
    for mass in range(60, 121):
        for shift_mm in range(0, 101, 5):
            c = deepcopy(reference)
            c['person']['mass_kg'] = float(mass)
            c['equipment']['mass_kg'] = equipment
            for side in inputs.p.SIDES:
                c['geometry'][side+'_eye_lower_local_m'][2] += shift_mm/1000
            dynamic, state, fit, _ = inputs.adapt(d, initial, eyes, c)
            physics = inputs.energy.PhysicsPorts(fit, 'consistent')
            base = dynamic.i22b.i21.a5b
            kin = inputs.p.body._kinematics(base.body, state.body_state_26)
            line = [physics.line_state(base, side, state.body_state_26, state.projectiles[side]) for side in inputs.p.SIDES]
            r = required_contact(kin['com'], [v['fairlead'] for v in line],
                                 [state.projectiles[side].p for side in inputs.p.SIDES],
                                 mass+equipment, base.gravity_m_per_s2)
            rows.append(dict(person_kg=mass, forward_shift_mm=shift_mm, **r))
    groups = []
    for shift in range(0, 101, 5):
        selected = [r for r in rows if r['forward_shift_mm'] == shift]
        groups.append(dict(forward_shift_mm=shift,
                           all_sampled_masses_fit_foot_and_pad=all(r['foot_region_necessary'] and r['original_pad_reachable'] for r in selected),
                           height_interval_m=[min(r['contact_height_relative_COM_m'] for r in selected), max(r['contact_height_relative_COM_m'] for r in selected)]))
    args.output.mkdir(parents=True)
    result = dict(scope=__doc__, equipment_kg=equipment, groups=groups, rows=rows,
                  physical_contact_implemented=False, posture_equilibrium_solved=False,
                  source_manifest=manifest, sources_unchanged=all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest() == v for k, v in manifest.items()))
    (args.output/'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    print(json.dumps(groups), flush=True)


if __name__ == '__main__':
    main()
