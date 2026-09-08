"""Inspect sample values and actual event brackets separately."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'results/r13d-switched-material/campaign'
report=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(1,3,figsize=(13,4.4),constrained_layout=True)
for i,row in enumerate(report['rows']):
    label=f"dt {row['dt']*1e6:g} us, event {row['event_tolerance']:.0e} s"
    axes[0].plot([x['time']*1e6 for x in row['trace']],[x['current'] for x in row['trace']],'.',label=label)
    event=next(x for x in row['events'] if x['reason']=='diode_zero')
    axes[1].plot([event['bracket_start']*1e6,event['time']*1e6],[i,i],'-|',label=label)
    axes[2].plot([x['time']*1e6 for x in row['trace']],[x['energy_error'] for x in row['trace']],'.-',label=label)
axes[0].set(title='Sampled current after power loss',xlabel='Time (microseconds)',ylabel='A')
axes[1].set(title='Localized diode-extinction brackets',xlabel='Time (microseconds)',ylabel='Run',yticks=range(4))
axes[1].ticklabel_format(axis='x',useOffset=False)
axes[2].set(title='Combined energy residual',xlabel='Time (microseconds)',ylabel='J')
for ax in axes: ax.grid(alpha=.25)
axes[0].legend(fontsize=7)
fig.suptitle('R13 electrical switching reference — same body, rope, rotors and electrical stores\n2 us soft-material verification; not operational-duration or physical validation',fontsize=12)
fig.savefig(folder/'switching.png',dpi=150)
