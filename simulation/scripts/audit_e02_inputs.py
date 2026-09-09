"""Separate input propagation from controller/design acceptance; render evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.run_e01_reduced_baseline import compare
from simulation.scripts.run_regression import manifest


def assess(row):
    s=row['summary']; e=row['energy']; init=row['initialization']
    numeric={k:(type(e[k]) in (float,int) and math.isfinite(e[k]) and 0<=e[k]<=limit) for k,limit in
             [('maximum_body_residual_j',.001),('maximum_rotor_residual_j',1e-8),('maximum_interface_mismatch_j',.02)]}
    operation=dict(completed=s['completed'] is True,no_support_release=s['support_release_occurred'] is False,
                   receivers_retained=s['receiver_seated_throughout'] is True,wall_retained=s['wall_support_lost_during_ascent'] is False,
                   terminal_brakes=s['holding_brakes_applied_at_terminal'] is True)
    targets={k:type(s[k]) in (float,int) and math.isfinite(s[k]) and 0<=s[k]<=v for k,v in
             [('final_rise_error_m',.004),('maximum_height_overshoot_m',.061)]}
    ready=init['ready'] is True and bool(init['initialization_gates']) and all(v is True for v in init['initialization_gates'].values())
    return dict(name=row['name'],numerical_gates=numeric,operation_gates=operation,motion_targets=targets,
                input_execution_passed=ready and all(numeric.values()) and all(operation.values()),
                motion_targets_passed=all(targets.values()))


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--report',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    raw=a.report.read_bytes(); r=json.loads(raw); before=manifest()
    if r['sources_unchanged'] is not True or r['input_unchanged'] is not True: p.error('Unchanged campaign required')
    rows=[assess(x) for x in r['rows']]
    baseline_path=ROOT/'simulation/results/e01-reduced-baseline/summary.json'; base_raw=baseline_path.read_bytes(); baseline=json.loads(base_raw)
    reference=compare(r['rows'][0]['summary'],baseline['rows'][0]['summary'])
    report=dict(rows=rows,reference_recovery=reference,input_interface_passed=all(x['input_execution_passed'] for x in rows) and reference['passed'],
                all_motion_targets_passed=all(x['motion_targets_passed'] for x in rows),hardware_predictive=False,
                evidence_sha256=hashlib.sha256(raw).hexdigest(),baseline_sha256=hashlib.sha256(base_raw).hexdigest(),source_manifest=before,
                scope='Bounded E02 input-interface evidence. Failed motion targets are retained, not a failed input adapter or a passed design.')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(2,1,figsize=(11,8),sharex=True)
    for row in r['rows']:
        samples=row['samples']; t=[s['elapsed_i2_2c_s'] for s in samples]
        ax[0].plot(t,[s['rise_m'] for s in samples],label=row['name'])
        ax[1].plot(t,[max(s['left_tension_n'],s['right_tension_n']) for s in samples])
    ax[0].axhline(.5,color='black',linestyle=':',label='0.5 m request'); ax[0].set_ylabel('Body rise (m)'); ax[0].legend(fontsize=8)
    ax[1].set_ylabel('Larger line tension (N)'); ax[1].set_xlabel('Simulation time (s)')
    for axis in ax: axis.grid(alpha=.2)
    fig.suptitle('Changed inputs produce recomputed supported motion\nProvisional reduced model; same controller, not hardware validation'); fig.tight_layout()
    a.output.mkdir(parents=True); fig.savefig(a.output/'comparison.png',dpi=140); plt.close(fig)
    report.update(sources_unchanged=before==manifest(),inputs_unchanged=raw==a.report.read_bytes() and base_raw==baseline_path.read_bytes())
    if not report['sources_unchanged'] or not report['inputs_unchanged']: raise RuntimeError('Changed audit sources or inputs')
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in report.items() if k!='source_manifest'},indent=2))
    return 0 if report['input_interface_passed'] else 1


if __name__=='__main__': main()
