"""Show saved rotor motion and actual hybrid contact-mode history."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; out=ROOT/'results/r13d-hybrid'
report=json.loads((out/'summary.json').read_text()); row=report['rows'][-1]; trace=row['trace']; events=row['events']
fig,axes=plt.subplots(1,3,figsize=(14,4.5))
for trial in report['rows']:
    axes[0].plot([t['time']*1e3 for t in trial['trace']],[t['v'][14] for t in trial['trace']],label=f"dt={trial['dt']*1e6:g} us")
axes[0].set(xlabel='time (ms)',ylabel='traction rotor speed (rad/s)',title='Finite brake stops the rotor'); axes[0].legend(fontsize=8)
axes[1].plot([t['time']*1e3 for t in trace],[t['friction_heat']*1e6 for t in trace])
axes[1].set(xlabel='time (ms)',ylabel='friction heat (microjoules)',title='Physical heat; projection work is separate')
boundaries=[0.,*(event['time']*1e3 for event in events),trace[-1]['time']*1e3]
values=np.array([events[0]['before'],*(event['after'] for event in events)]).T
cmap=ListedColormap(('#4477aa','#66aa55','#ee8866','#cccccc')); norm=BoundaryNorm((-1.5,-.5,.5,1.5,2.5),4)
mesh=axes[2].pcolormesh(boundaries,np.arange(6),values,cmap=cmap,norm=norm,shading='flat')
axes[2].set_yticks(np.arange(5)+.5,['rope 1','rope 2','rope 3','rope 4','brake'])
axes[2].set(xlabel='time (ms)',title='Rope reverses slip; brake reaches stick')
bar=fig.colorbar(mesh,ax=axes[2],ticks=(-1,0,1,2),fraction=.05,pad=.02); bar.ax.set_yticklabels(('slip -','stick','slip +','off'))
fig.suptitle('R13.d hybrid reference: a rotor stop is not a claim that all rope/body motion has stopped')
fig.tight_layout(); fig.savefig(out/'hybrid-events.png',dpi=150); plt.close(fig)
