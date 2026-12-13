"""Read-only aggregation of contact-first receipts; never overwrite a campaign."""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = [
    'contact-first-original-v1', 'contact-first-front-v1',
    'contact-first-front75-v1', 'contact-first-mass-range-v1',
    'contact-first-refinement-v1', 'contact-first-power-loss-v1',
    'contact-first-remote-loss-v1',
    'contact-first-power-refined-v1',
]


def classify(row):
    """The legacy 'completed' means ascent completed, not fault stop completed."""
    s = row.get('summary', {})
    a = s.get('contact_audit', {})
    expected_fault = {'none': 'NONE', 'dual_drive_power_loss': 'DRIVE_POWER_LOSS',
                      'remote_heartbeat_loss': 'REMOTE_TIMEOUT'}[row['fault_requested']]
    fault = expected_fault != 'NONE'
    terminal = 'I2_2C_FAULT_BRAKE_HELD' if fault else 'I2_2C_SHORT_SUPPORTED_ASCENT_COMPLETE'
    gates = dict(execution_completed=bool(row['execution_completed']),
                 expected_terminal=s.get('terminal_state') == terminal,
                 expected_fault=s.get('fault_code') == expected_fault,
                 terminal_brakes=bool(s.get('holding_brakes_applied_at_terminal', False)),
                 numerical=bool(row.get('passed_numerical_gates', False)),
                 final_speed=s.get('final_com_speed_m_per_s', math.inf) <= .015,
                 final_angular_speed=s.get('final_body_angular_speed_rad_per_s', math.inf) <= .030,
                 no_ground=a.get('maximum_ground_force_N', math.inf) <= 1e-9,
                 no_brace=a.get('maximum_brace_force_N', math.inf) <= 1e-9 and a.get('maximum_brace_torque_Nm', math.inf) <= 1e-9,
                 retained_wall=bool(a.get('evaluations', 0)) and (a.get('minimum_wall_normal_N') or 0.) >= 20. and not s.get('wall_support_lost_during_ascent', True))
    if fault:
        gates['descent'] = s.get('fault_descent_m', math.inf) <= .150
    else:
        gates['rise'] = abs(s.get('achieved_rise_m', math.inf)-.5) <= .010
        gates['overshoot'] = s.get('maximum_height_overshoot_m', math.inf) <= .075
    return dict(gates=gates, reduced_pad_pass=all(gates.values()),
                foot_region_necessary_pass=bool(a.get('evaluations', 0)) and a.get('foot_region_violation_count', 1) == 0,
                actual_foot_model=False, wearable_qualified=False)


def compare(coarse, fine):
    a, b = coarse['summary'], fine['summary']
    rise = abs(a['achieved_rise_m']-b['achieved_rise_m'])
    tension = abs(a['maximum_tension_n']-b['maximum_tension_n'])
    gates = dict(same_inputs=coarse['inputs'] == fine['inputs'],
                 same_outcome=(a['fault_code'], a['terminal_state']) == (b['fault_code'], b['terminal_state']),
                 both_numerical=coarse['passed_numerical_gates'] and fine['passed_numerical_gates'],
                 rise=rise <= .002, tension=tension <= 2.)
    return dict(gates=gates, passed=all(gates.values()), rise_difference_m=rise,
                peak_tension_difference_N=tension)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.output.exists():
        p.error('Fresh output required')
    receipts, campaigns, raw, hashes = [], [], {}, {}
    for directory in DIRECTORIES:
        folder = ROOT/'work'/directory
        campaign = json.loads((folder/'summary.json').read_bytes())
        campaigns.append(campaign)
        if not campaign['sources_unchanged']:
            raise ValueError('A producing campaign changed sources: '+directory)
        hashes[str((folder/'summary.json').relative_to(ROOT))] = hashlib.sha256((folder/'summary.json').read_bytes()).hexdigest()
        for compact in campaign['rows']:
            path = folder/(compact['name']+'.json')
            row = json.loads(path.read_bytes())
            key = str(path.relative_to(ROOT))
            hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
            raw[key] = row
            s = row.get('summary', {})
            receipts.append(dict(path=key, name=row['name'], person_kg=row['inputs']['person']['mass_kg'],
                                 dt_s=row['dt_s'], requested_fault=row['fault_requested'],
                                 producing_report_pass=row['decision']['reduced_pad_case_passed'],
                                 decision=classify(row), failure=row['failure'],
                                 initialization_gates=row['initialization']['initialization_gates'],
                                 rise_m=s.get('achieved_rise_m'), overshoot_m=s.get('maximum_height_overshoot_m'),
                                 peak_tension_N=s.get('maximum_tension_n'), peak_current_A=s.get('maximum_phase_current_a'),
                                 fault_descent_m=s.get('fault_descent_m'), contact=s.get('contact_audit')))
    physics = [{k: v for k, v in c['source_manifest'].items() if k.startswith('simulation/src/')} for c in campaigns]
    if not all(p == physics[0] for p in physics):
        raise ValueError('Compared physics revisions disagree')
    nominal = [r for r in receipts if '-original-' in r['name'] and r['requested_fault'] == 'none' and r['dt_s'] == .0005]
    nominal.sort(key=lambda r: r['person_kg'])
    if [r['person_kg'] for r in nominal] != [60., 70., 80., 90., 100., 110., 120.]:
        raise ValueError('Missing or duplicate nominal mass coordinate')
    refinement = []
    for mass in (60., 120.):
        coarse = next(r for r in nominal if r['person_kg'] == mass)
        fine = next(r for r in receipts if r['person_kg'] == mass and r['dt_s'] == .00025 and r['requested_fault'] == 'none')
        refinement.append(dict(person_kg=mass, **compare(raw[coarse['path']], raw[fine['path']])))
    faults = [r for r in receipts if r['requested_fault'] != 'none' and r['dt_s'] == .0005]
    if {(r['person_kg'], r['requested_fault']) for r in faults} != {(m, f) for m in (60., 120.) for f in ('dual_drive_power_loss', 'remote_heartbeat_loss')} or len(faults) != 4:
        raise ValueError('Missing or duplicate endpoint fault coordinate')
    power_coarse = next(r for r in faults if r['person_kg'] == 120 and r['requested_fault'] == 'dual_drive_power_loss')
    power_fine = next(r for r in receipts if r['person_kg'] == 120 and r['requested_fault'] == 'dual_drive_power_loss' and r['dt_s'] == .00025)
    power_comparison = compare(raw[power_coarse['path']], raw[power_fine['path']])
    # Coarse numerical failure remains a failure. Do not report the comparison
    # as both runs qualified; separately test only the declared output changes.
    power_outputs = all(v for k, v in power_comparison['gates'].items() if k != 'both_numerical')
    selected_faults = [power_fine if r is power_coarse else r for r in faults]
    # Stable source-bound exact input/output evidence; no existing files changed.
    statics_path = ROOT/'work/contact-first-statics-v1/summary.json'
    statics = json.loads(statics_path.read_bytes())
    hashes[str(statics_path.relative_to(ROOT))] = hashlib.sha256(statics_path.read_bytes()).hexdigest()
    result = dict(scope=__doc__, nominal_mass_coverage_kg=[r['person_kg'] for r in nominal],
                  nominal_all_pass=all(r['decision']['reduced_pad_pass'] for r in nominal),
                  refinement=refinement, coarse_faults_all_pass=all(r['decision']['reduced_pad_pass'] for r in faults),
                  selected_faults_all_pass=all(r['decision']['reduced_pad_pass'] for r in selected_faults),
                  all_declared_fault_checks_met=all(r['decision']['reduced_pad_pass'] for r in selected_faults) and power_outputs,
                  power_loss_comparison=power_comparison, power_loss_outputs_agree=power_outputs,
                  fault_selection_note='120 kg power loss uses the separately declared half-step case if it passes. Its coarse failure remains recorded; this is not two qualified fault resolutions.',
                  actual_feet_implemented=False, all_real_people_60_120kg_validated=False,
                  manufactured_layout_selected=False, hardware_qualified=False,
                  same_physics_revision=True, input_receipt_hashes=hashes, cases=receipts,
                  classification_note='Legacy completed=false is correct for fault-stopped ascents. Review uses the explicit expected fault-held terminal, without altering physical receipts or limits.',
                  reporter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
    lines = ['| Person | Rise | Overshoot | Peak line load | Peak phase current | Required wall-contact height relative to COM |',
             '| --- | ---: | ---: | ---: | ---: | --- |']
    for r in nominal:
        a = r['contact']
        lines.append(f"| {r['person_kg']:g} kg | {r['rise_m']:.4f} m | {r['overshoot_m']*1000:.1f} mm | {r['peak_tension_N']:.1f} N | {r['peak_current_A']:.2f} A | {a['minimum_contact_height_m']:+.3f} to {a['maximum_contact_height_m']:+.3f} m |")
    (args.output/'table.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), layout='constrained')
    colors = plt.get_cmap('viridis')
    for r in nominal:
        samples = raw[r['path']]['samples']
        t = [s['elapsed_i2_2c_s'] for s in samples]
        colour = colors((r['person_kg']-60)/70)
        label = f"{r['person_kg']:g} kg"
        axes[0].plot(t, [s['rise_m'] for s in samples], color=colour, label=label)
        axes[1].plot(t, [s['wall_cop_m'][1]-s['com_m'][1] for s in samples], color=colour)
    axes[0].axhline(.5, color='gray', linestyle='--', linewidth=1)
    axes[0].set(title='Continuous reduced climb / stop / hold', xlabel='Time (s)', ylabel='Body rise (m)')
    axes[0].legend(ncol=2, fontsize=8)
    axes[1].axhspan(-1.1, -.4, color='green', alpha=.12, label='Declared foot-region screen')
    axes[1].axhline(0, color='gray', linestyle='--', linewidth=1)
    axes[1].set(title='Passing motion needs torso contact', xlabel='Time (s)', ylabel='Contact height relative to COM (m)', ylim=(-1.15, .45))
    axes[1].legend(fontsize=8, loc='lower left')
    x = [r['forward_shift_mm'] for r in statics['groups']]
    axes[2].fill_between(x, [r['height_interval_m'][0] for r in statics['groups']], [r['height_interval_m'][1] for r in statics['groups']], color='navy', alpha=.6)
    axes[2].plot(x, [sum(r['height_interval_m'])/2 for r in statics['groups']], color='navy')
    axes[2].axhspan(-.6, -.4, color='green', alpha=.12, label='Foot band ∩ existing pad reach')
    failed_shifts = [g for g in statics['groups'] if g['forward_shift_mm'] in (75, 100)]
    axes[2].scatter([g['forward_shift_mm'] for g in failed_shifts], [sum(g['height_interval_m'])/2 for g in failed_shifts], marker='x', color='crimson', s=60, label='Dynamic initialization failed')
    axes[2].set(title='Static balance alone is insufficient', xlabel='Forward pickup shift (mm)', ylabel='Initial required contact height (m)')
    axes[2].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=.2)
    fig.suptitle('60–120 kg person + 66.743 kg common carried load\nConditional pad model; no implemented feet, launch continuity, or hardware validation', fontsize=12)
    fig.savefig(args.output/'contact-first-results.png', dpi=170)
    fig.savefig(args.output/'contact-first-results.svg')
    print(json.dumps({k: result[k] for k in ('nominal_all_pass', 'refinement', 'coarse_faults_all_pass', 'selected_faults_all_pass', 'power_loss_outputs_agree', 'same_physics_revision')}))


if __name__ == '__main__':
    main()
