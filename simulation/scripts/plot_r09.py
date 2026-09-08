"""State-derived mesh sensitivity figure for the dynamic slack pickup."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'results/r09/summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(1,2,figsize=(11,4.3),layout='constrained')
for row in data['mesh']:
    trace=row['trace']
    axes[0].plot([r[0]*1000 for r in trace],[r[1] for r in trace],label=str(row['cells'])+' cells')
axes[0].set(xlabel='Time (ms)',ylabel='Maximum cable tension (N)',title='A compliant connector pulls an initially slack cable')
axes[0].legend(fontsize=8)
axes[1].plot([r['cells'] for r in data['mesh']],[r['peak_force'] for r in data['mesh']],'o-')
axes[1].set(xlabel='Cable cells',ylabel='Peak over the complete trace (N)',title='Coarse-grid peak was not reliable')
for ax in axes: ax.grid(alpha=.25)
fig.suptitle('R09 toy verification case — provisional material, not a person-load prediction',fontsize=12)
fig.savefig(ROOT/'results/r09/slack-pickup.png',dpi=150)
plt.close(fig)
