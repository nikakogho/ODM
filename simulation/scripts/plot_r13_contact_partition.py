"""Show retained truncated-contact and partitioned-contact trajectories."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
fig,axes=plt.subplots(2,2,figsize=(11,7),layout='constrained')
for directory,label,style in [('r13-fixed-material-capstan-probe','Single contact patch (50 cap)','--'),('r13-fixed-material-capstan-chunked','Disjoint 16-edge patches','-')]:
    report=json.loads((ROOT/'results'/directory/'summary.json').read_text())
    for row in report['rows']:
        if row['turns']!=6.: continue
        column=0 if row['per_turn']==32 else 1; trace=row['trace']; t=[x['time']*1e6 for x in trace]
        axes[0,column].plot(t,[x['contacts'] for x in trace],style,label=label)
        axes[1,column].plot(t,[x['maximum_speed'] for x in trace],style,label=label)
        axes[0,column].set_title(f"6 turns / {row['per_turn']} edges per turn")
        if row['failure']:
            axes[1,column].annotate('Budget stop; not a complete run',xy=(t[-1],trace[-1]['maximum_speed']),xytext=(15,4),arrowprops={'arrowstyle':'->'},fontsize=9)
for ax in axes.ravel(): ax.grid(alpha=.25); ax.set_xlabel('Simulated time (microseconds)')
axes[0,0].set_ylabel('Active contacts'); axes[1,0].set_ylabel('Maximum node speed (m/s)'); axes[0,0].legend(fontsize=8)
fig.suptitle('R13 contact-cap diagnosis — experimental transient, not a holding test\nPhysical rope masses and elastic elements unchanged; passivity/runtime gates still open',fontsize=12)
out=ROOT/'results'/'r13-fixed-material-capstan-chunked'/'contact-cap-diagnosis.png'; fig.savefig(out,dpi=150); print(out)
