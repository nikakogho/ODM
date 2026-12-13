"""Forward E04 comparison with two body-fixed compliant virtual wall contacts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
import hashlib
import json
import math
import multiprocessing as mp
from pathlib import Path
from unittest.mock import patch

from scripts import contact_passive as baseline
from scripts.contact_passive import screen, transition

V = transition.body3d
ROOT = screen.ROOT
PROTOCOL = ROOT / 'work/contact-rows-v1/protocol.json'
INVERSE = PROTOCOL.with_name('inverse.json')
PLAN = json.loads(PROTOCOL.read_bytes())
LIMITS = PLAN['limits']
FIXTURE = ROOT / 'simulation/configs/contact-fixture-v1.json'
REFERENCE = ROOT / 'work/contact-passive-v1/summary.json'
ZERO = (0., 0., 0.)


def tip_velocity(kin, arm):
    return kin['vl'][2] + V.cross(kin['wl'], arm)[2]


def calibrate(s, kin, wall, heights):
    """Match initial total normal and pitch moment before the first dynamics tick."""
    lo, hi = heights
    if hi <= lo or wall.normal_n <= 0:
        raise ValueError('Expected ordered rows and positive total normal')
    top = ((kin['com'][1]-lo)*wall.normal_n - wall.moment_about_com_n_m[0])/(hi-lo)
    forces = (wall.normal_n-top, top)
    tips, depths = [], []
    for y, n in zip(heights, forces, strict=True):
        arm = V.sub((0., y, s.wall_plane_z_m), kin['pl'])
        # Normal speed is independent of this arm's Z coordinate.
        damping = .5*s.wall_damping_n_s_per_m*max(0., tip_velocity(kin, arm))
        depth = (n-damping)/(.5*s.wall_stiffness_n_per_m)
        if not 0 < n < .5*s.wall_capacity_n or not math.isfinite(depth) or depth <= 0:
            raise ValueError('No positive unsaturated initial compression')
        rest_arm = V.add(arm, (0., 0., depth))
        tips.append(V.rotate(V.quat_conjugate(kin['ql']), rest_arm))
        depths.append(depth)
    return tuple(tips), dict(initial_y_m=heights, initial_normals_N=forces,
                             initial_compressions_m=depths)


def evaluate_rows(s, kin, tips):
    """World -Z normals. All applied moments and work come from the current pose."""
    cap = s.wall_capacity_n/2
    loads, depths, points = [], [], []
    power = 0.
    for tip in tips:
        arm = V.rotate(kin['ql'], tip)
        x, y, z = V.add(kin['pl'], arm)
        depth = max(0., z-s.wall_plane_z_m)
        speed = tip_velocity(kin, arm)
        n = 0.
        if depth > 0:
            n = min(cap, .5*(s.wall_stiffness_n_per_m*depth
                             + s.wall_damping_n_s_per_m*max(0., speed)))
        loads.append(n)
        depths.append(depth)
        points.append((x, y, s.wall_plane_z_m))
        power -= n*speed
    total = sum(loads)
    com = kin['com']
    if total:
        x, y = (sum(n*p[i] for n, p in zip(loads, points))/total for i in (0, 1))
    else:
        x, y = com[:2]
    cop = x, y, s.wall_plane_z_m
    force = (0., 0., -total)
    usage = max(max(loads)/cap, abs(x-com[0])/s.wall_half_width_m,
                abs(y-com[1])/s.wall_half_height_m)
    wall = transition.ContactWrench(
        force_n=force, torque_about_lower_n_m=V.cross(V.sub(cop, kin['pl']), force),
        moment_about_com_n_m=V.cross(V.sub(cop, com), force), cop_world_m=cop,
        normal_n=total, penetration_m=max(depths), utilization=usage, saturated=usage >= 1.)
    work_rate = V.dot(force, kin['vl']) + V.dot(wall.torque_about_lower_n_m, kin['wl'])
    return wall, loads, abs(power-work_rate)


def wrench_error(a, b):
    return max(abs(x-y) for k in ('force_n', 'torque_about_lower_n_m', 'moment_about_com_n_m')
               for x, y in zip(getattr(a, k), getattr(b, k)))


class RowWorld(screen.AuditWorld):
    """Initialize with the registered active equilibrium. Discard its controller thereafter."""
    def __init__(self, *args, **kwargs):
        self.tips = None
        super().__init__(*args, **kwargs)
        cfg = json.loads(FIXTURE.read_bytes())
        eye_y = .5*sum(self.initial_lines[side]['fairlead'][1] for side in ('left', 'right'))
        heights = [eye_y + y - cfg['eye_y_m'] for y in cfg['roller_rows_y_m']]
        reference = self.last_eval.wall
        self.tips, initial = calibrate(self.base, self.initial_kin, reference, heights)
        wall, _, _ = evaluate_rows(self.base, self.initial_kin, self.tips)
        error = wrench_error(reference, wall)
        if error > LIMITS['initial_wrench_tolerance_si']:
            raise ValueError('Initial wall wrench mismatch')
        self.audit = dict(**initial, local_tips_m=self.tips, initial_wrench_error=error,
                          evaluations=0, minimum_share=1., minimum_normal_N=[math.inf, math.inf],
                          loss_evaluations=[0, 0], below_share_evaluations=0,
                          max_power_difference_W=0., maximum_utilization=0.,
                          max_abs_lateral_offset_m=0., max_abs_yaw_moment_Nm=0.)

    @contextmanager
    def _boundary(self):
        with super()._boundary():
            if self.tips is None:
                yield
            else:
                # Only inside a single trajectory's isolated worker process.
                with patch.object(transition, '_contact_wrenches', self.contact):
                    yield

    def contact(self, s, context, body, force, moment):
        if context.ground_contact_enabled or context.brace_fraction or not context.wall_contact_enabled:
            raise ValueError('Unexpected contact regime')
        kin = V._kinematics(s.i21.a5b.body, body)
        wall, loads, power_error = evaluate_rows(s, kin, self.tips)
        audit = self.audit
        audit['evaluations'] += 1
        audit['maximum_utilization'] = max(audit['maximum_utilization'], wall.utilization)
        audit['max_abs_lateral_offset_m'] = max(audit['max_abs_lateral_offset_m'],
                                                abs(wall.cop_world_m[0]-kin['com'][0]))
        audit['max_abs_yaw_moment_Nm'] = max(audit['max_abs_yaw_moment_Nm'],
                                             abs(wall.moment_about_com_n_m[1]))
        audit['max_power_difference_W'] = max(audit['max_power_difference_W'], power_error)
        for i, n in enumerate(loads):
            audit['minimum_normal_N'][i] = min(audit['minimum_normal_N'][i], n)
            audit['loss_evaluations'][i] += int(n <= 0.)
        share = min(loads)/wall.normal_n if wall.normal_n > 0 else 0.
        audit['minimum_share'] = min(audit['minimum_share'], share)
        audit['below_share_evaluations'] += int(share < LIMITS['minimum_row_share'])
        ground = transition.ContactWrench(
            force_n=ZERO, torque_about_lower_n_m=ZERO, moment_about_com_n_m=ZERO,
            cop_world_m=(kin['com'][0], s.ground_plane_y_m, kin['com'][2]),
            normal_n=0., penetration_m=0., utilization=0., saturated=False)
        return ZERO, ZERO, ground, wall, 0., 0.

    def result(self):
        result = super().result()
        result.summary['row_audit'] = dict(**self.audit, expected_evaluations=5*self.index+1)
        result.summary['model_boundaries']['wall'] = 'two independent unilateral normals on lower body'
        return result


def run_case(case):
    kg, dt = case
    ref = json.loads((ROOT/'simulation/scenarios/e02_supported_reference.json').read_bytes())
    equipment = math.fsum(r['mass_kg'] for r in json.loads(screen.PACKAGE.read_bytes())['components'])
    cfg = screen.config_for(ref, 'original', float(kg), equipment)
    p = screen.inputs.p
    d, x, eyes, _ = p.prepare_reference(p.load_inputs(p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    row = screen.run_case(d, x, eyes, cfg, cfg['name']+'-none', 'none', None, dt, world_class=RowWorld)
    print(case, row['elapsed_s'], row['failure'], row.get('summary', {}).get('fault_code'),
          row.get('summary', {}).get('row_audit', {}).get('minimum_share'), flush=True)
    return baseline.compact(row)


def checked_sources():
    inverse = json.loads(INVERSE.read_bytes())
    if not inverse['compression_pass'] or sum(c['n'] for c in inverse['cases']) != 3697:
        raise ValueError('Inverse comparison incomplete or rejected')
    for name, sha in inverse['hashes'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != sha:
            raise ValueError('Changed inverse source: '+name)
    prior = json.loads(REFERENCE.read_bytes())
    if (not prior['active_reproduced'] or not prior['sources_unchanged']
            or prior['source_manifest'] != baseline.sources()):
        raise ValueError('Changed active or fixed comparison')
    if any(LIMITS[k] != v for k, v in baseline.PLAN['limits'].items() if k != 'fixed_height_error_m'):
        raise ValueError('Original numerical limits changed')
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (PROTOCOL, FIXTURE, REFERENCE, INVERSE, Path(__file__).resolve())}
    return hashes, prior['active']


def assess(row, old):
    matched = all(row[k] == old[k] for k in (
        'name', 'kg', 'dt_s', 'input_hash', 'initialization_hash', 'initial_frame_hash'))
    a = row.get('summary', {}).get('row_audit')
    return dict(matched_start=matched, mission=row['decision']['reduced_pad_case_passed'],
                initial_wrench=bool(a and a['initial_wrench_error'] <= LIMITS['initial_wrench_tolerance_si']),
                complete_audit=bool(a and a['evaluations'] == a['expected_evaluations']),
                both_loaded=bool(a and not any(a['loss_evaluations'])),
                row_share=bool(a and a['minimum_share'] >= LIMITS['minimum_row_share']))


def report():
    before, active = checked_sources()
    cases = PLAN['cases_kg_dt_s']
    if cases != baseline.PLAN['fixed_cases_kg_dt_s']:
        raise ValueError('Mismatched grid')
    with ProcessPoolExecutor(max_workers=len(cases), mp_context=mp.get_context('spawn')) as pool:
        results = list(pool.map(run_case, cases, timeout=1800))
    for row, old in zip(results, active, strict=True):
        row['checks'] = assess(row, old)
    pairs = [baseline.pair(*(r for r in results if r['kg'] == kg)) for kg in (60, 120)]
    unchanged = before == checked_sources()[0]
    retained = (unchanged and all(all(r['checks'].values()) for r in results)
                and all(pair['agreement'] for pair in pairs))
    return dict(scope=PLAN['scope'], hashes=before, sources_unchanged=unchanged,
                rows=results, comparisons=pairs, retain_for_modelling=retained)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output
    if out.exists():
        parser.error('Fresh output required')
    data = report()
    with out.open('x', encoding='utf-8', newline='\n') as fp:
        json.dump(data, fp, indent=2, allow_nan=False)
        fp.write('\n')
    print(data['comparisons'], data['retain_for_modelling'])
