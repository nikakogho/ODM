"""Plot retained actual-state fixture evidence, including failed gates."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
d=json.loads(a.input.read_text());f=d['frames'];t=[r['time'] for r in f]
fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
for key,label in [('hook_x','Hook'),('paid','Paid rope')]:axes[0].plot(t,[r[key] for r in f],label=label)
axes[0].set_ylabel('Position / length (m)');axes[0].legend()
axes[1].plot(t,[r['tension'] for r in f]);axes[1].axhline(100,color='gray',ls='--',label='Fixture target 100 N')
axes[1].set_ylabel('Hook-end tension (N)');axes[1].legend()
axes[2].plot(t,[r['energy_error'] for r in f]);axes[2].axhline(-.05,color='gray',ls='--',label='Numerical limit -0.05 J')
axes[2].set_ylabel('Accounted energy error (J)');axes[2].set_xlabel('Physical time (s)');axes[2].legend()
for ax in axes:
    ax.grid(alpha=.2)
    if d['capture_time'] is not None:ax.axvline(d['capture_time'],color='gray',alpha=.5)
fig.suptitle('Closed-material fixture: initial run FAILS energy / quiet-hold gates')
fig.savefig(a.output,dpi=150)
