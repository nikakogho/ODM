"""Plot accepted limiter samples and localized trip windows."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
parser=argparse.ArgumentParser(); parser.add_argument('folder',type=Path); args=parser.parse_args()
report=json.loads((args.folder/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(1,3,figsize=(13,4.3),constrained_layout=True)
for i,row in enumerate(report['rows']):
    label=f"dt={row['dt']*1e6:g} us"
    t=[x['time']*1e6 for x in row['trace']]
    axes[0].plot(t,[x['limiter_torque'] for x in row['trace']],'.',label=label)
    if row['bracket'] is not None: axes[1].plot([x*1e6 for x in row['bracket']],[i,i],'-|',label=label)
    axes[2].plot(t,[x['energy_error'] for x in row['trace']],'.-',label=label)
axes[0].set(title='Sampled limiter torque: zero after opening',xlabel='Time (microseconds)',ylabel='N m')
axes[1].set(title='Actual trip-time brackets',xlabel='Time (microseconds)',ylabel='Run',yticks=(0,1))
axes[1].ticklabel_format(axis='x',useOffset=False)
axes[2].set(title='Combined energy residual',xlabel='Time (microseconds)',ylabel='J')
for ax in axes: ax.grid(alpha=.25); ax.legend(fontsize=8)
fig.suptitle('R13 latched mechanical disconnection — threshold-adjacent numerical test\nProvisional soft material; selected test threshold is not a physical part rating',fontsize=12)
fig.savefig(args.folder/'limiter.png',dpi=150)
