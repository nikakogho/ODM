"""Compare actual saved reference and compiled articulated stop traces."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]; folder=ROOT/'results/r13d-compiled-hermite/event-campaign'
report=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(1,2,figsize=(10,4.3),constrained_layout=True)
for row in report['rows']:
    t=[x['time']*1e3 for x in row['trace']]
    for ax,key in zip(axes,('rotor_speed','friction_heat')):
        ax.plot(t,[x[key] for x in row['trace']],'.-',label=row['backend'])
for ax in axes:
    for event in report['rows'][0]['events']: ax.axvline(event['time']*1e3,color='gray',alpha=.25,linestyle=':')
    ax.grid(alpha=.25); ax.legend(); ax.set_xlabel('Time (milliseconds)')
axes[0].set(title='Traction rotor stopping',ylabel='rad/s')
axes[1].set(title='Accumulated physical friction heat',ylabel='J')
fig.suptitle('Reference and compiled material backend: same contact-event sequence\nDots are saved samples; vertical lines are localized events; soft-material reference',fontsize=12)
fig.savefig(folder/'backend-equivalence.png',dpi=150)
