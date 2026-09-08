"""Saved physical state only: orientation, rotor stop and numerical ledgers."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'results/r13d-world-orientation'
report=json.loads((out/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
for row in report['rows']:
    trace=row['trace']; t=np.array([s['time'] for s in trace])*1e3
    q=np.array([s['q'] for s in trace]); v=np.array([s['v'] for s in trace]); label=f"dt {row['dt']*1e6:g} us"
    # This campaign rotates almost exclusively about world z. Plot actual
    # quaternion components, not a reconstructed human/rope animation.
    axes[0,0].plot(t,q[:,9],label=label)
    axes[0,1].plot(t,v[:,14],label=label)
    axes[1,0].plot(t,[s['energy_error'] for s in trace],label=label)
    axes[1,1].plot(t,[s['heat']*1e3 for s in trace],label=label)
for ax in axes.flat: ax.set_xlabel('Time (ms)'); ax.grid(alpha=.25); ax.legend()
axes[0,0].axhline(0,color='black',lw=.8); axes[0,0].set_ylabel('Quaternion scalar w'); axes[0,0].set_title('Crossing 180 degrees does not stop the simulation')
axes[0,1].set_ylabel('Relative traction rotor speed (rad/s)'); axes[0,1].set_title('Finite brake stops the rotor; rope still slips')
axes[1,0].set_ylabel('Accounted energy residual (J)'); axes[1,0].set_title('Numerical discrepancy, not physical heat')
axes[1,1].set_ylabel('Accumulated friction heat (mJ)'); axes[1,1].set_title('Actual dissipative ledger')
fig.suptitle('R13.d closed low-order material reference — not a person-support qualification')
fig.savefig(out/'world-orientation.png',dpi=160)
