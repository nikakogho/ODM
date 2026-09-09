"""Render saved reduced clutch state, never invented engagement animation."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'simulation/results/r13-clutch-soft-engagement/summary.json'
row=json.loads(source.read_text())['rows'][-1]; trace=row['trace']
t=[r['time_s']*1000 for r in trace]
fig,axes=plt.subplots(3,1,figsize=(10,9),sharex=True,layout='constrained')
axes[0].plot(t,[r['q'][2]*1000 for r in trace],color='#275ea3')
axes[0].axhline(3,color='gray',ls='--',label='nominal closed depth')
axes[0].set_ylabel('Engagement depth (mm)'); axes[0].legend(loc='lower right')
axes[1].plot(t,[r['actuator_force_N'] for r in trace],label='ideal actuator')
axes[1].plot(t,[r['contact_force_N'] for r in trace],label='tooth contact')
axes[1].set_ylabel('Axial force (N)'); axes[1].legend()
axes[2].plot(t,[r['contact_torque_Nm'] for r in trace],color='#af422a',label='tooth torque')
axes[2].set_ylabel('Torque (Nm)'); axes[2].set_xlabel('Time (ms)'); axes[2].legend()
for ax in axes:
    ax.axvline(32,color='black',ls=':',alpha=.6); ax.grid(alpha=.2)
axes[0].set_title('Reduced clutch: gentle closing, then load, then actuator power off\nSaved 0.5 ms samples omit between-sample peaks; no strength qualification')
axes[2].text(.82,.12,'actuator off at 32 ms',fontsize=9,transform=axes[2].transAxes)
fig.savefig(source.parent/'clutch-reference.png',dpi=150)
