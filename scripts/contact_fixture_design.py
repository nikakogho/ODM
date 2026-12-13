"""Two-body static fixture screen. No trajectories, material ratings or human fit."""
import argparse
from copy import deepcopy
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'simulation/configs/contact-fixture-v1.json'
CONTRACT = ROOT / 'docs/contact-fixture-contract-2026-10-23.md'


def unit(v):
    v = np.asarray(v, dtype=float)
    length = np.linalg.norm(v)
    if not np.isfinite(v).all() or length <= 0:
        raise ValueError('Finite nonzero direction required')
    return v / length


def wrench(point, force, com):
    """Sagittal Fy, Fz, Mx, with original repository coordinates."""
    f = np.asarray(force, dtype=float)
    moment = np.cross(np.asarray(point)-com, f)
    return np.array([f[1], f[2], moment[0]])


def solve(config, person_kg, equipment_kg, variant='rollers', rise_m=0.):
    c = deepcopy(config)
    if variant not in ('rollers', 'feet_fixed', 'feet_adjusted'):
        raise ValueError('Unknown layout')
    if not all(math.isfinite(v) and v > 0 for v in (person_kg, equipment_kg, c['gravity_m_s2'])):
        raise ValueError('Positive finite masses and gravity required')
    if not math.isfinite(rise_m):
        raise ValueError('Finite rise required')
    offset = np.array([0., rise_m, 0.])
    pc = np.asarray(c['person_com_m'], dtype=float)+offset
    ec = np.asarray(c['equipment_com_m'], dtype=float)+offset
    combined = (person_kg*pc+equipment_kg*ec)/(person_kg+equipment_kg)
    eye_z = c['eye_z_m'] if variant == 'rollers' else c['foot_eye_z_m']
    if variant == 'feet_adjusted':
        h = c['anchor_y_m']-c['eye_y_m']-rise_m
        contact_offset_y = c['foot_y_m']-c['eye_y_m']
        # Whole-body moment balance with zero vertical wall friction.
        eye_z = (h*combined[2]-contact_offset_y*c['anchor_z_m'])/(h-contact_offset_y)
    eye_center = np.array([0., c['eye_y_m']+rise_m, eye_z])
    if c['anchor_y_m'] <= eye_center[1] or c['anchor_z_m'] <= eye_z:
        raise ValueError('Lines must point upward and wallward')
    names = ['line_each_N', 'seat_pair_N', 'upper_pair_N', 'back_normal_N']
    names += ['roller_low_N', 'roller_high_N'] if variant == 'rollers' else ['feet_normal_N']
    columns, branch_sets = [], []

    def column(branches):
        vector = np.zeros(6)
        for body, point, force in branches:
            index, com = (0, pc) if body == 'person' else (3, ec)
            vector[index:index+3] += wrench(point, force, com)
        columns.append(vector)
        branch_sets.append(branches)

    rope_branches = []
    for sign in (-1, 1):
        eye = eye_center + [sign*c['eye_half_width_m'], 0., 0.]
        anchor = np.array([sign*c['anchor_half_width_m'], c['anchor_y_m'], c['anchor_z_m']])
        rope_branches.append(('equipment', eye, unit(anchor-eye)))
    column(rope_branches)
    for name in ('seat', 'upper'):
        branches = []
        for sign in (-1, 1):
            lateral = np.array([sign*c['strap_half_width_m'], 0., 0.])
            pp = np.asarray(c[name+'_person_m']) + offset + lateral
            ep = np.asarray(c[name+'_equipment_m']) + offset + lateral
            direction = unit(ep-pp)/2.
            branches += [('person', pp, direction), ('equipment', ep, -direction)]
        column(branches)
    back = np.asarray(c['back_contact_m'])+offset
    column([('person', back, np.array([0., 0., 1.])),
            ('equipment', back, np.array([0., 0., -1.]))])
    for y in (c['roller_rows_y_m'] if variant == 'rollers' else [c['foot_y_m']]):
        body = 'equipment' if variant == 'rollers' else 'person'
        branches = [(body, np.array([sign*c['roller_half_width_m'], y+rise_m, c['wall_z_m']]),
                     np.array([0., 0., -.5])) for sign in (-1, 1)]
        column(branches)
    matrix = np.column_stack(columns)
    g = c['gravity_m_s2']
    rhs = np.array([person_kg*g, 0., 0., equipment_kg*g, 0., 0.])
    solution, _, rank, _ = np.linalg.lstsq(matrix, rhs, rcond=None)
    residue = matrix@solution-rhs
    loads = dict(zip(names, map(float, solution)))
    branches = []
    for name, magnitude, directions in zip(names, solution, branch_sets):
        for body, point, direction in directions:
            branches.append(dict(channel=name, body=body, point_m=point.tolist(),
                                 force_N=(magnitude*direction).tolist()))
    for body, com, mass in (('person', pc, person_kg), ('equipment', ec, equipment_kg)):
        branches.append(dict(channel='gravity', body=body, point_m=com.tolist(), force_N=[0., -mass*g, 0.]))
    independent = reconstruct(branches, {'person': pc, 'equipment': ec})
    n = sum(loads[k] for k in names if k.startswith(('roller_', 'feet_')))
    row_share = min(loads['roller_low_N'], loads['roller_high_N'])/n if variant == 'rollers' and n > 0 else None
    equilibrium = float(np.max(np.abs(residue))) < c['residual_tolerance'] and all(
        max(abs(v) for v in values) < c['residual_tolerance'] for values in independent.values())
    unilateral = min(solution) >= -c['residual_tolerance']
    contact_margin = row_share is not None and row_share >= c['minimum_row_share'] if variant == 'rollers' else True
    cop = sum(loads['roller_'+k+'_N']*y for k, y in zip(('low', 'high'), c['roller_rows_y_m']))/n if variant == 'rollers' else c['foot_y_m']
    return dict(variant=variant, person_kg=person_kg, equipment_kg=equipment_kg, rise_m=rise_m,
                person_com_m=pc.tolist(), equipment_com_m=ec.tolist(), combined_com_m=combined.tolist(),
                eye_z_m=float(eye_z), loads=loads, wall_total_N=n, contact_y_local_m=float(cop),
                minimum_roller_row_share=row_share, matrix_rank=int(rank),
                max_equilibrium_residual=float(np.max(np.abs(residue))), independent_residuals=independent,
                equilibrium=bool(equilibrium), unilateral=bool(unilateral), contact_margin=bool(contact_margin),
                admitted=bool(equilibrium and unilateral and contact_margin), branches=branches)


def reconstruct(branches, centres):
    """Independent full 3D F and r x F, explicitly expanded without solver matrix."""
    result = {body: [0.]*6 for body in centres}
    for b in branches:
        body = b['body']
        x, y, z = [p-c for p, c in zip(b['point_m'], centres[body])]
        fx, fy, fz = b['force_N']
        values = [fx, fy, fz, y*fz-z*fy, z*fx-x*fz, x*fy-y*fx]
        result[body] = [a+v for a, v in zip(result[body], values)]
    return result


def interface_loads(row, config):
    """Loads on pickup brackets relative to an explicit notional frame root."""
    values = []
    for branch in row['branches']:
        if branch['channel'] != 'line_each_N':
            continue
        sign = 1 if branch['point_m'][0] > 0 else -1
        root = np.array([sign*.20, row['rise_m'], -.65])
        force = np.asarray(branch['force_N'])
        moment = np.cross(np.asarray(branch['point_m'])-root, force)
        values.append(dict(side='right' if sign > 0 else 'left', root_m=root.tolist(),
                           load_point_m=branch['point_m'], force_N=force.tolist(),
                           moment_Nm=moment.tolist(), resultant_N=float(np.linalg.norm(force)),
                           resultant_moment_Nm=float(np.linalg.norm(moment))))
    return values


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Fresh output directory required')
    config = json.loads(CONFIG.read_bytes())
    package = ROOT/config['equipment_mass_source']
    equipment = math.fsum(r['mass_kg'] for r in json.loads(package.read_bytes())['components'])
    sources = [Path(__file__), CONFIG, CONTRACT, package]
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    nominal = [solve(config, m, equipment) for m in range(60, 121)]
    sensitivity = []
    for mass, height, person_z, equipment_z in itertools.product((60, 120), (1.25, 1.75), (-.475, -.425), (-.675, -.625)):
        c = deepcopy(config)
        c['anchor_y_m'] = height
        c['person_com_m'][2] = person_z
        c['equipment_com_m'][2] = equipment_z
        row = solve(c, mass, equipment)
        row['anchor_y_m'] = height
        sensitivity.append(row)
    motion = [solve(config, m, equipment, rise_m=rise) for m, rise in itertools.product((60, 90, 120), (0., .025, .050))]
    feet = [solve(config, m, equipment, variant) for variant, m in itertools.product(('feet_fixed', 'feet_adjusted'), (60, 90, 120))]
    # At fixed geometry the matrix is mass-independent and RHS affine in mass.
    # Nonnegative endpoint forces imply nonnegative forces throughout 60..120.
    affine_error = max(abs(row['loads'][k]-(nominal[0]['loads'][k]+(row['person_kg']-60)/60*(nominal[-1]['loads'][k]-nominal[0]['loads'][k])))
                       for row in nominal for k in row['loads'])
    all_roller = nominal+sensitivity+motion
    envelope = {k: dict(min=min(r['loads'][k] for r in all_roller), max=max(r['loads'][k] for r in all_roller)) for k in nominal[0]['loads']}
    result = dict(scope=__doc__, config=config, equipment_kg=equipment,
                  nominal_all_admitted=all(r['admitted'] for r in nominal),
                  sensitivity_all_admitted=all(r['admitted'] for r in sensitivity),
                  short_traverse_statics_all_admitted=all(r['admitted'] for r in motion),
                  max_affine_interpolation_error_N=affine_error,
                  minimum_roller_row_share=min(r['minimum_roller_row_share'] for r in all_roller),
                  load_envelope_N=envelope, nominal=nominal, sensitivity=sensitivity, traverse=motion, feet=feet,
                  nominal_120kg_pickup_root_loads=interface_loads(nominal[-1], config),
                  source_hashes=hashes, physical_measurements_taken=False, structural_members_rated=False,
                  passive_stability_proven=False, human_harness_validated=False)
    args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    table = ['| Person kg | Line each N | Lower strap each N | Upper strap each N | Back normal N | Low/high roller rows N |',
             '| ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in nominal:
        if row['person_kg'] % 10:
            continue
        l = row['loads']
        table.append(f"| {row['person_kg']} | {l['line_each_N']:.1f} | {l['seat_pair_N']/2:.1f} | {l['upper_pair_N']/2:.1f} | {l['back_normal_N']:.1f} | {l['roller_low_N']:.1f} / {l['roller_high_N']:.1f} |")
    (args.output/'loads.md').write_text('\n'.join(table)+'\n', encoding='utf-8')
    draw(config, nominal, sensitivity, args.output)
    print(json.dumps({k: result[k] for k in ('nominal_all_admitted', 'sensitivity_all_admitted', 'short_traverse_statics_all_admitted', 'minimum_roller_row_share', 'load_envelope_N', 'max_affine_interpolation_error_N')}))
    print(json.dumps([dict(variant=r['variant'], person_kg=r['person_kg'], eye_z_m=r['eye_z_m'], admitted=r['admitted'], equilibrium=r['equilibrium'], minimum_force_N=min(r['loads'].values())) for r in feet]))


def draw(c, nominal, sensitivity, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    fig, axes = plt.subplots(1, 3, figsize=(15, 6), layout='constrained')
    ax = axes[0]
    ax.axvline(0, color='black', lw=3)
    ax.add_patch(Rectangle((-.55, -.45), .20, 1., facecolor='#cce5ff', edgecolor='#2467a7'))
    ax.plot([-.65, -.65], [-.4, .75], color='#555555', lw=5, label='Equipment frame')
    for y in c['roller_rows_y_m']:
        ax.plot([-.65, 0], [y, y], color='#777777', lw=2)
        ax.plot(0, y, 'o', color='#db7633', ms=9)
    for name in ('seat', 'upper'):
        pp, ep = c[name+'_person_m'], c[name+'_equipment_m']
        ax.plot([pp[2], ep[2]], [pp[1], ep[1]], color='#9a3b72', lw=3)
    ax.plot([-.65, -.55], [0, 0], color='#4a9649', lw=5)
    ax.plot([c['eye_z_m'], c['anchor_z_m']], [0, c['anchor_y_m']], color='#133f80', lw=2)
    ax.plot(c['anchor_z_m'], c['anchor_y_m'], '^', color='#133f80', ms=10)
    for point, label, color in ((c['person_com_m'], 'Person COM', '#2467a7'), (c['equipment_com_m'], 'Equipment COM', '#555555')):
        ax.plot(point[2], point[1], '+', ms=12, mew=2, color=color)
    ax.annotate('Upper row: +0.55 m', (0, .55), (-.05, .88), ha='right', arrowprops=dict(arrowstyle='->'), fontsize=9)
    ax.annotate('Lower row: -0.20 m', (0, -.20), (-.05, -.55), ha='right', arrowprops=dict(arrowstyle='->'), fontsize=9)
    ax.annotate('4 tension-only straps\n(two pairs overlap)', (-.56, .30), (-1.12, 1.06), fontsize=9, arrowprops=dict(arrowstyle='->'))
    ax.text(-1.12, -.89, 'Arms pass beside the surrogate,\nnot through its body.', fontsize=9)
    ax.set(xlim=(-1.2, .1), ylim=(-1.0, 1.65), xlabel='Z towards wall (m)', ylabel='Y above initial person COM (m)', title='Fixed geometry; unoccupied fixture')
    ax.set_aspect('equal')
    ax = axes[1]
    mass = [r['person_kg'] for r in nominal]
    for key, scale, label in (('line_each_N', 1., 'Each support line'), ('seat_pair_N', .5, 'Each lower strap'), ('upper_pair_N', .5, 'Each upper strap'), ('back_normal_N', 1., 'Back contact')):
        ax.plot(mass, [scale*r['loads'][key] for r in nominal], label=label)
    ax.set(xlabel='Person-surrogate total mass (kg)', ylabel='Static force (N)', title='Separate 66.743 kg equipment load')
    ax.legend(fontsize=9)
    ax = axes[2]
    ax.axhspan(c['roller_rows_y_m'][0], c['roller_rows_y_m'][1], color='#ddeddd', label='Fixed roller span')
    ax.plot(mass, [r['contact_y_local_m'] for r in nominal], color='navy', label='Required resultant: nominal')
    ax.scatter([r['person_kg'] for r in sensitivity], [r['contact_y_local_m'] for r in sensitivity], marker='x', color='#a84d21', label='Declared geometry corners')
    ax.set(xlabel='Person-surrogate total mass (kg)', ylabel='Wall resultant height Y (m)', title='Contact distribution comes from balance')
    ax.legend(fontsize=8, loc='lower center')
    for ax in axes:
        ax.grid(alpha=.2)
    fig.suptitle('Physical test candidate: fixed rollers + real tension straps\nStatic equilibrium only; stiffness, migration, stability and structural capacity require physical engineering/evidence', fontsize=12)
    fig.savefig(output/'fixture.png', dpi=170)
    fig.savefig(output/'fixture.svg')


if __name__ == '__main__':
    main()
