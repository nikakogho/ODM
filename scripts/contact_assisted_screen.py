"""Bounded E04 geometry comparison; no new physics or wearable qualification.

The wall-pad model chooses a bounded centre of pressure. Audit the required
contact at every RK stage; never relabel that actuator/contact as human feet.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import time

from simulation.src.odm_sim import e02_engineering_inputs as inputs
from simulation.src.odm_sim import e04_split_drive as model
from simulation.scripts.run_e04_campaign import run_case

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'work/n10-disconnect-package-v2/candidate.json'
CONTRACT = ROOT / 'docs/contact-first-contract-2026-10-23.md'
LAYOUTS = {'original': (0., 0.), 'front': (0., .10), 'front75': (0., .075),
           'raised_front': (.10, .10)}


def empty_audit():
    return dict(evaluations=0, minimum_contact_height_m=None,
                maximum_contact_height_m=None, maximum_brace_force_N=0.,
                maximum_brace_torque_Nm=0., maximum_ground_force_N=0.,
                maximum_wall_normal_N=0., minimum_wall_normal_N=None,
                foot_region_violation_count=0)


def observe(audit, evaluation):
    n = float(evaluation.wall.normal_n)
    if not math.isfinite(n) or n < 0:
        raise ValueError('Nonnegative finite normal force required')
    audit['evaluations'] += 1
    audit['maximum_wall_normal_N'] = max(audit['maximum_wall_normal_N'], n)
    audit['minimum_wall_normal_N'] = n if audit['minimum_wall_normal_N'] is None else min(audit['minimum_wall_normal_N'], n)
    for key, value in [('maximum_brace_force_N', evaluation.brace_force_n),
                       ('maximum_brace_torque_Nm', evaluation.brace_torque_n_m),
                       ('maximum_ground_force_N', evaluation.ground.force_n)]:
        norm = math.sqrt(sum(v*v for v in value))
        if not math.isfinite(norm):
            raise ValueError('Finite reaction required')
        audit[key] = max(audit[key], norm)
    if n <= 1e-9:
        audit['foot_region_violation_count'] += 1
        return
    # Wall normal points along -Z, so Mx = -dy*N. This uses the
    # actual applied contact wrench, not the requested controller moment.
    dy = -float(evaluation.wall.moment_about_com_n_m[0]) / n
    if not math.isfinite(dy):
        raise ValueError('Finite contact location required')
    for key, func in [('minimum_contact_height_m', min), ('maximum_contact_height_m', max)]:
        audit[key] = dy if audit[key] is None else func(audit[key], dy)
    if not -.40 >= dy >= -1.10:
        audit['foot_region_violation_count'] += 1


class AuditWorld(model.SplitWorld):
    def __init__(self, *args, **kwargs):
        self.contact_audit = empty_audit()
        super().__init__(*args, **kwargs)
        observe(self.contact_audit, self.last_eval)

    def _step(self):
        previous = self.index
        super()._step()
        if self.index != previous:
            for evaluation in self.stages:
                observe(self.contact_audit, evaluation)

    def result(self):
        result = super().result()
        result.summary['contact_audit'] = deepcopy(self.contact_audit)
        return result


def config_for(reference, layout, mass, equipment):
    if layout not in LAYOUTS or not math.isfinite(mass) or not 60 <= mass <= 120:
        raise ValueError('Declared layout and 60–120 kg person required')
    if not math.isfinite(equipment) or equipment <= 0:
        raise ValueError('Explicit positive carried mass required')
    c = deepcopy(reference)
    c['name'] = f'contact-first-{layout}-{mass:g}kg'
    c['provenance'] = 'E04 alternative traction architecture; common N10 carried-load subtotal only, NOT imported winding package geometry or hardware.'
    c['person']['mass_kg'] = mass
    c['equipment']['mass_kg'] = equipment
    for side in ('left', 'right'):
        eye = c['geometry'][side+'_eye_lower_local_m']
        eye[1] += LAYOUTS[layout][0]
        eye[2] += LAYOUTS[layout][1]
    return inputs.validate(c)


def assess(row):
    s = row.get('summary', {})
    a = s.get('contact_audit', {})
    fault = row['fault_requested'] != 'none'
    checks = dict(
        completed=row['execution_completed'] and (s.get('terminal_state') == 'I2_2C_FAULT_BRAKE_HELD' if fault else bool(s.get('completed', False))),
        terminal_brakes=bool(s.get('holding_brakes_applied_at_terminal', False)),
        numerical=bool(row.get('passed_numerical_gates', False)),
        expected_outcome=(s.get('fault_code', 'NONE') != 'NONE' if fault else s.get('fault_code') == 'NONE'),
        final_speed=s.get('final_com_speed_m_per_s', math.inf) <= .015,
        final_angular_speed=s.get('final_body_angular_speed_rad_per_s', math.inf) <= .030,
        no_ground=a.get('maximum_ground_force_N', math.inf) <= 1e-9,
        no_brace=a.get('maximum_brace_force_N', math.inf) <= 1e-9 and a.get('maximum_brace_torque_Nm', math.inf) <= 1e-9,
        retained_wall=not s.get('wall_support_lost_during_ascent', True) and a.get('minimum_wall_normal_N', 0.) >= 20.,
    )
    if fault:
        expected = {'dual_drive_power_loss': 'DRIVE_POWER_LOSS', 'remote_heartbeat_loss': 'REMOTE_TIMEOUT'}[row['fault_requested']]
        checks['expected_outcome'] = s.get('fault_code') == expected
        checks['fault_descent'] = s.get('fault_descent_m', math.inf) <= .150
    else:
        checks['rise_error'] = s.get('final_rise_error_m', math.inf) <= .010
        checks['overshoot'] = s.get('maximum_rise_m', math.inf) <= .575
    return dict(checks=checks, reduced_pad_case_passed=all(checks.values()),
                foot_region_necessary_screen=bool(a.get('evaluations', 0)) and a.get('foot_region_violation_count', 1) == 0,
                physical_foot_contact_implemented=False, hardware_selected=False,
                full_60_to_120kg_range_proven=False)


def source_manifest():
    paths = [Path(__file__), CONTRACT, PACKAGE,
             ROOT/'simulation/scenarios/e02_supported_reference.json',
             ROOT/'simulation/scripts/run_e04_campaign.py']
    paths += list((ROOT/'simulation/src/odm_sim').glob('*.py'))
    paths += list((ROOT/'simulation/scenarios').glob('*.json'))
    return {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--layouts', nargs='+', choices=LAYOUTS, default=list(LAYOUTS))
    parser.add_argument('--masses', nargs='+', type=float, default=[60., 90., 120.])
    parser.add_argument('--dt', type=float, choices=[.0005, .00025], default=.0005)
    parser.add_argument('--fault', choices=['none', 'dual_drive_power_loss', 'remote_heartbeat_loss'], default='none')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output required')
    start = time.perf_counter()
    before = source_manifest()
    reference = json.loads((ROOT/'simulation/scenarios/e02_supported_reference.json').read_bytes())
    package = json.loads(PACKAGE.read_bytes())
    equipment = math.fsum(r['mass_kg'] for r in package['components'])
    d, x, eyes, _ = inputs.p.prepare_reference(inputs.p.load_inputs(inputs.p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    args.output.mkdir(parents=True)
    results = []
    for layout in args.layouts:
        for mass in args.masses:
            if time.perf_counter()-start > 1800:
                raise TimeoutError('Initial investigation budget reached; preserve existing receipts')
            c = config_for(reference, layout, mass, equipment)
            name = c['name']+'-'+args.fault
            print('Running '+name, flush=True)
            row = run_case(d, x, eyes, c, name, args.fault, None if args.fault == 'none' else 2.5,
                           args.dt, world_class=AuditWorld)
            decision = assess(row)
            row['decision'] = decision
            path = args.output/(name+'.json')
            path.write_text(json.dumps(row, indent=2, allow_nan=False), encoding='utf-8')
            compact = {k: v for k, v in row.items() if k not in ('inputs', 'frames', 'samples', 'initialization', 'energy')}
            results.append(compact)
            print(json.dumps(dict(name=name, elapsed_s=row['elapsed_s'], failure=row['failure'],
                                  **decision, contact=row.get('summary', {}).get('contact_audit'))), flush=True)
            report = dict(scope=__doc__, equipment_load_kg=equipment, dt_s=args.dt,
                          rows=results, source_manifest=before, sources_unchanged=before == source_manifest(),
                          elapsed_s=time.perf_counter()-start)
            (args.output/'summary.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')


if __name__ == '__main__':
    main()
