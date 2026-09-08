"""Saved field/ledger comparison for evolving distributed material spans."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'results/r13d-distributed-evolution'
data=json.loads((out/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
for row in data['rows']:
    label=f"{row['cells']} cells, {row['dt']*1e6:g} us"
    field=np.array(row['field_velocity']); u=np.linspace(0,1,field.shape[1])
    for k in (0,1): axes[0,k].plot(u,np.linalg.norm(field[k],axis=1),label=label)
    t=np.array([x['time'] for x in row['trace']])*1000
    axes[1,0].plot(t,[x['energy_error'] for x in row['trace']],label=label)
    axes[1,1].plot(t,[x['minimum_normal'] for x in row['trace']],label=label)
for k,title in enumerate(('Feed span','Active span')):
    axes[0,k].set_title(title+' material speed at final returned time'); axes[0,k].set_xlabel('Normalized span coordinate'); axes[0,k].set_ylabel('Speed (m/s)')
axes[1,0].set_title('Numerical accounted-energy discrepancy'); axes[1,0].set_ylabel('Energy residual (J)')
axes[1,1].set_title('Unilateral guide pressure check'); axes[1,1].set_ylabel('Minimum normal force per length (N/m)')
for ax in axes[1]: ax.set_xlabel('Time (ms)')
for ax in axes.flat: ax.grid(alpha=.25); ax.legend(fontsize=8)
fig.suptitle('Closed distributed reference — soft material, not a supported-person qualification')
fig.savefig(out/'distributed-evolution.png',dpi=160)
