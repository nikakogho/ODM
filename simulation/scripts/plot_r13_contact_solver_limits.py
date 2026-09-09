"""Make numerical damping and unresolved equivalence visible."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]/'results'
explicit=json.loads((ROOT/'r13-penalty-capstan-warm/summary.json').read_text())['rows'][-1]
implicit=json.loads((ROOT/'r13-implicit-penalty-small-ops/summary.json').read_text())['rows'][-1]
fig,axes=plt.subplots(1,2,figsize=(12,4.7),layout='constrained')
for row,label in ((explicit,'Explicit candidate (friction gate open)'),(implicit,'Implicit candidate (0.50 microsecond step)')):
    axes[0].plot([r['time']*1e6 for r in row['trace']],[r['speed'] for r in row['trace']],label=label)
axes[0].set(ylabel='Maximum rope-node speed (m/s)',xlabel='Time (microseconds)',title='Fast transient is not yet solver-independent')
trace=implicit['trace']; t=[r['time']*1e6 for r in trace]
axes[1].plot(t,[r['heat'] for r in trace],label='Physical friction loss')
axes[1].plot(t,[r['numerical_kinetic_loss'] for r in trace],label='Numerical kinetic loss — NOT heat')
axes[1].set(ylabel='Accumulated energy (J)',xlabel='Time (microseconds)',title='Implicit damping is substantial and disclosed')
for ax in axes: ax.grid(alpha=.25); ax.legend(fontsize=8)
fig.suptitle('R13 / six-turn, 64-edge-per-turn experimental cylinder\nDifferent numerical friction treatments; no equivalence or supported-body seal',fontsize=12)
out=ROOT/'r13-implicit-penalty-small-ops/solver-comparison.png'; fig.savefig(out,dpi=150); print(out)
