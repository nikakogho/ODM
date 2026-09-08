"""Planar sag/contact visualization from saved physical node positions."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'results/r10/summary.json').read_text(encoding='utf-8'))['contact'][-1]
fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
for snapshot in data['snapshots']:
    p=snapshot['positions']
    axes[0].plot([x[0] for x in p],[x[1] for x in p],label=f'{1000*snapshot["time"]:.0f} ms')
axes[0].axhline(.28,color='black',ls='--',label='Plane contact surface')
axes[0].set(xlabel='World x (m)',ylabel='World y (m)',title='Cable nodes: sag, impact and rebound')
axes[0].set_aspect('equal',adjustable='datalim'); axes[0].legend(fontsize=8,ncol=2)
trace=data['trace']; axes[1].plot([r[0]*1000 for r in trace],[r[1] for r in trace])
axes[1].set(xlabel='Time (ms)',ylabel='Plane reaction (N)',title='Contact force is computed, not animated')
for ax in axes: ax.grid(alpha=.25)
fig.suptitle('R10 toy planar cable — fixed endpoints, distributed mass and compliant obstacle',fontsize=12)
fig.savefig(ROOT/'results/r10/planar-contact.png',dpi=150)
plt.close(fig)
