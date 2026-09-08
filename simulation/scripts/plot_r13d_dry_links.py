"""Plot measured common-solve dry contact outputs, not invented animation."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
folder=ROOT/'results/r13d-dry-links/campaign'
report=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
for row in report['rows']:
    trace=row['trace']; t=[x['time']*1e6 for x in trace]; label=f"dt={row['dt']*1e6:g} us"
    axes[0,0].plot(t,[x['relative_speeds'][0] for x in trace],'.',label=label)
    axes[0,1].plot(t,[x['forces'][0] for x in trace],'.',label=label)
    axes[1,0].plot(t,[x['relative_speeds'][1] for x in trace],'.',label=label)
    axes[1,1].plot(t,[x['energy_error'] for x in trace],label=label)
for ax in (axes[0,0],axes[0,1],axes[1,0]):
    event=report['rows'][-1]['events'][0]
    ax.axvline(event['time']*1e6,color='black',linestyle=':',label='localized stick event')
for ax,title,y in zip(axes.flat,('Clutch: speed difference approaches zero','Clutch: friction torque changes at sticking','Second link: its own relative motion','Total energy accounting residual'),('rad/s','N m','rad/s','J')):
    ax.set(title=title,xlabel='Time (microseconds)',ylabel=y); ax.grid(alpha=.25); ax.legend()
fig.suptitle('R13 shared body / rope / brake / two dry links\nDots are output samples; dotted line is the actual event, equal in both runs\n20 us soft-material test — no powered drive or limiter latch yet',fontsize=12)
fig.savefig(folder/'dry-links.png',dpi=150)
