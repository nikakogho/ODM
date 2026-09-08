"""Plot saved R12 evidence, never inferred trajectory data."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
r=json.loads((ROOT/'results/r12/summary.json').read_text())
fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
axes[0].plot([x['cells'] for x in r['mesh']],[x['peak_guide_force'] for x in r['mesh']],'o-')
axes[0].set(xlabel='Cable cells',ylabel='Peak guide force (N)',title='2 ms transient: spatial refinement')
axes[0].grid(alpha=.3)
for key,label in [('100_steps_seconds','Exact block (setup excluded)'),('midpoint_100_steps_seconds','Midpoint (same step, inaccurate phase)')]:
    axes[1].plot([x['cells'] for x in r['linear']],[1000*x[key] for x in r['linear']],'o-',label=label)
axes[1].set(xlabel='Cable cells',ylabel='Wall time for 100 steps (ms)',title='25 m cable, EA = 2.5 MN')
axes[1].legend(fontsize=8); axes[1].grid(alpha=.3)
fig.suptitle('R12 numerical evidence — provisional component models, not physical validation')
fig.savefig(ROOT/'results/r12/solver-resolution.png',dpi=150)
