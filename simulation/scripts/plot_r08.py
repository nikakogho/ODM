"""Static scientific figure derived only from saved R08 state traces."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
report=json.loads((ROOT/'results/r08/summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(1,2,figsize=(12,4.6),layout='constrained')
names={'motoring':'Powered motoring','command_loss_freewheel':'Command lost: freewheel',
       'control_power_loss_diodes':'Control power lost: diodes','insufficient_dump_overvoltage':'Insufficient dump (failure)'}
for key,name in names.items():
    trace=report['faults'][key]['trace']
    axes[0].plot([r[0]*1000 for r in trace],[r[1] for r in trace],label=name)
    axes[1].plot([r[0]*1000 for r in trace],[r[2]/trace[0][2] if trace[0][2] else r[2]/report['faults'][key]['omega'] for r in trace],label=name)
axes[0].axhline(80,color='black',ls='--',lw=1,label='80 V model boundary')
axes[0].set(ylabel='DC bus voltage (V)',xlabel='Time (ms)',title='Opening the battery does not empty the bus')
axes[1].set(ylabel='Speed / initial speed (motoring: / final speed)',xlabel='Time (ms)',title='Different electrical paths cause different braking')
for ax in axes: ax.grid(alpha=.25)
axes[0].legend(fontsize=8)
fig.suptitle('R08 illustrative fault scenarios — differing initial speeds; not a like-for-like performance comparison',fontsize=11)
fig.savefig(ROOT/'results/r08/electrical-faults.png',dpi=150)
plt.close(fig)
