"""Saved-state comparison plots; no invented body or cable animation."""
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser();p.add_argument('coarse',type=Path);p.add_argument('fine',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
rows=[json.loads(path.read_text()) for path in (a.coarse,a.fine)]
fig,axes=plt.subplots(3,2,figsize=(12,10));fig.suptitle('Continuous rotating fixture: timestep comparison FAILED',fontsize=16)
for data,label in zip(rows,('Coarse adaptive step','Half step')):
    t=np.array([r['time'] for r in data]);q=np.array([r['q'] for r in data]);v=np.array([r['v'] for r in data])
    series=(q[:,7],v[:,7],q[:,6],[r['tension'][0] for r in data],q[:,0],[r['energy_error'] for r in data])
    for ax,y in zip(axes.flat,series):ax.plot(t,y,label=label,linewidth=1.2)
for ax,title,units in zip(axes.flat,('Middle cable-node position','Middle cable-node velocity','Material paid out','Tension at equipment','Equipment centre position','Accounted energy discrepancy'),('X (m)','X speed (m/s)','Length (m)','Force (N)','X (m)','Energy (J)')):
    ax.set(title=title,xlabel='Time (s)',ylabel=units);ax.grid(alpha=.2)
axes[0,0].legend();fig.text(.5,.015,'Capture occurs near 0.49 s. Energy agreement alone does not establish trajectory convergence.',ha='center',fontsize=11)
fig.tight_layout(rect=(0,.04,1,.96));a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=150)
