"""Saved common-state event and conservation diagnostics."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]; out=ROOT/'results/r13d-articulated-hybrid'
data=json.loads((out/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
for row in data['rows']:
    trace=row['trace']; t=np.array([x['time'] for x in trace])*1e3; label=f"{row['dt']*1e6:g} us"
    axes[0,0].plot(t,[x['rotor_speed'] for x in trace],label=label)
    event_times=[0.,*[e['time']*1e3 for e in row['events']],float(t[-1])]
    event_counts=[0,*range(1,len(row['events'])+1),len(row['events'])]
    axes[0,1].step(event_times,event_counts,where='post',label=label)
    axes[1,0].plot(t,[x['energy_error'] for x in trace],label=label)
    axes[1,1].plot(t,[x['joint_gap'] for x in trace],label=label)
for ax in axes.flat: ax.set_xlabel('Time (ms)'); ax.grid(alpha=.25); ax.legend()
axes[0,0].set_title('Finite brake arrests the traction rotor'); axes[0,0].set_ylabel('Relative speed (rad/s)')
axes[0,1].set_title('Localized rope/brake mode changes'); axes[0,1].set_ylabel('Cumulative event count')
axes[1,0].set_title('Complete material/body/rotor energy accounting'); axes[1,0].set_ylabel('Numerical energy discrepancy (J)')
axes[1,1].set_title('Body joint remains connected during the stop'); axes[1,1].set_ylabel('Joint position gap (m)')
fig.suptitle('One evolving articulated/material state — zero-gravity reference, not supported ascent')
fig.savefig(out/'articulated-hybrid.png',dpi=160)
