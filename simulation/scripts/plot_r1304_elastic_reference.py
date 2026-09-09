"""Visualize saved independent elastic-reference errors, not invented animation."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.run_regression import manifest


def main():
    source=ROOT/'simulation/results/r1304-elastic-reference-v2/summary.json'
    output=ROOT/'simulation/results/r1304-elastic-plot-v2'
    if output.exists(): raise ValueError('Refusing overwrite')
    raw=source.read_bytes(); report=json.loads(raw)
    if report['passed'] is not True: raise ValueError('Passing reference evidence required')
    rows=report['rows']; before=manifest(); fig,axes=plt.subplots(1,2,figsize=(11,4.5))
    fine=rows[-1]['trace']; axes[0].plot([p['time_s'] for p in fine],[1000*p['exact_displacement_m'][0] for p in fine],color='black',label='Independent exact reference')
    for row in (rows[0],rows[-1]):
        axes[0].plot([p['time_s'] for p in row['trace']],[1000*p['displacement_m'][0] for p in row['trace']],label=f"Solver step {row['dt']*1000:g} ms",ls='--')
    axes[0].set(xlabel='Time (s)',ylabel='First free node displacement (mm)',title='Elastic cable motion — no physical damping')
    axes[0].legend(fontsize=8)
    for field,label in [('relative_position_error','Displacement'),('relative_velocity_error','Velocity')]:
        axes[1].loglog([r['dt']*1000 for r in rows],[r[field]*100 for r in rows],'o-',label=label)
    axes[1].axhline(1.,color='black',ls=':',label='1% acceptance limit')
    axes[1].set(xlabel='Time step (ms)',ylabel='Maximum trajectory error (%)',title='Error against independent matrix exponential')
    axes[1].set_xticks([r['dt']*1000 for r in rows],labels=[f"{r['dt']*1000:g}" for r in rows])
    axes[1].minorticks_off()
    axes[1].legend(fontsize=8)
    for ax in axes: ax.grid(alpha=.2)
    fig.suptitle('R13.04 independent reference: three taut axial elements, no capstan contact')
    fig.tight_layout(); output.mkdir(parents=True); fig.savefig(output/'reference.png',dpi=140); plt.close(fig)
    (output/'summary.json').write_text(json.dumps(dict(input_sha256=hashlib.sha256(raw).hexdigest(),input_unchanged=raw==source.read_bytes(),source_manifest=before,sources_unchanged=before==manifest()),indent=2))


if __name__=='__main__': main()
