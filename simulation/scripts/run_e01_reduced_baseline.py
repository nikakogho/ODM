"""Recover the existing supported 3D model, not a new physics implementation."""
import argparse
import json
import math
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import stage12a2_energy_ports as m
from simulation.scripts.run_regression import manifest


def compare(a,b):
    position=math.dist(a['final_com_m'],b['final_com_m'])
    tension=abs(a['maximum_tension_n']-b['maximum_tension_n'])
    if not all(math.isfinite(v) for v in (position,tension)): raise ValueError('Nonfinite comparison')
    return dict(final_position_difference_m=position,peak_tension_difference_n=tension,
                passed=position<=.002 and tension<=2.)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest(); start=time.perf_counter(); a.output.mkdir(parents=True)
    config=json.loads((ROOT/'simulation/scenarios/stage_12a2_energy_ports.json').read_text())
    inputs=m.prior.load_inputs(ROOT/'simulation'/config['reference_scenario'])
    dynamic,initial,eyes,_=m.prior.prepare_reference(inputs)
    case=next(c for c in dynamic.cases if c.name=='nominal_short_supported_ascent')
    setup=time.perf_counter()-start; rows=[]
    for dt in (.0005,.00025):
        began=time.perf_counter(); world=m.EnergyWorld(dynamic,case,initial,eyes,dt_s=dt)
        result=world.run()
        rows.append(dict(dt_s=dt,elapsed_s=time.perf_counter()-began,summary=result.summary,
                         energy=world.energy,samples=result.samples,events=result.events))
        (a.output/'partial.json').write_text(json.dumps(rows,indent=2,allow_nan=False))
        print(json.dumps(dict(dt_s=dt,elapsed_s=rows[-1]['elapsed_s'],summary=result.summary)),flush=True)
    limits=config['acceptance_gates']; gates={}
    for i,row in enumerate(rows):
        s=row['summary']; e=row['energy']
        gates[str(i)+'_completed']=s['completed'] is True
        gates[str(i)+'_no_support_release']=s['support_release_occurred'] is False
        for key,budget in [('maximum_body_residual_j','maximum_body_energy_residual_j'),('maximum_rotor_residual_j','maximum_rotor_energy_residual_j'),('maximum_interface_mismatch_j','maximum_interface_work_mismatch_j')]:
            gates[str(i)+'_'+key]=e[key]<=limits[budget]
        gates[str(i)+'_rise']=s['final_rise_error_m']<=limits['maximum_nominal_final_rise_error_m']
        gates[str(i)+'_overshoot']=s['maximum_height_overshoot_m']<=limits['maximum_nominal_height_overshoot_m']
    refinement=compare(rows[0]['summary'],rows[1]['summary']); gates['refinement']=refinement['passed']
    gates['sources_unchanged']=before==manifest()
    report=dict(checkpoint='E01 baseline numerical recovery only',passed=all(gates.values()),gates=gates,
                refinement=refinement,setup_elapsed_s=setup,total_elapsed_s=time.perf_counter()-start,
                rows=rows,source_manifest=before,person_mass_kg=120,equipment_mass_kg=40,
                hardware_predictive=False,new_physics_enabled=False,
                limitations=config['not_modeled'])
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True)
    for row in rows:
        samples=row['samples']; t=[s['elapsed_i2_2c_s'] for s in samples]; label=f"{row['dt_s']*1000:g} ms step"
        axes[0].plot(t,[s['rise_m'] for s in samples],label=label)
        axes[1].plot(t,[max(s['left_tension_n'],s['right_tension_n']) for s in samples],label=label)
    axes[0].axhline(dynamic.commanded_rise_m,color='black',linestyle=':',label='Requested rise')
    axes[0].set_ylabel('Body rise (m)'); axes[1].set_ylabel('Larger line tension (N)'); axes[1].set_xlabel('Simulation time (s)')
    for ax in axes: ax.grid(alpha=.2); ax.legend()
    fig.suptitle('Existing reduced 3D supported ascent — provisional inputs\n120 kg person + 40 kg equipment; not hardware validation')
    fig.tight_layout(); fig.savefig(a.output/'baseline.png',dpi=150); plt.close(fig)
    print(json.dumps(dict(passed=report['passed'],gates=gates,refinement=refinement)))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
