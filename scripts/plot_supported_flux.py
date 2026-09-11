"""Saved-data comparison, no extrapolation to full duty."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Fresh output required')
fig,axes=plt.subplots(1,2,figsize=(10,4.3),layout='constrained')
for directory,label in [('r13-supported-flux-reference-v2','100 N m: slips'),('r13-supported-flux-hold-v1','150 N m: holds')]:
    rows=[json.loads((Path('work')/directory/f'{n}-0.5.json').read_text()) for n in (4,8,16)]
    axes[0].plot([r['cells'] for r in rows],[r['payout']*1000 for r in rows],'o-',label=label)
    axes[1].plot([r['cells'] for r in rows],[r['body_displacement']*1e9 for r in rows],'o-',label=label)
for ax in axes:ax.set_xlabel('Cable cells');ax.set_xticks([4,8,16]);ax.grid(alpha=.2)
axes[0].set_ylabel('Line payout after 1 ms (mm)');axes[0].legend();axes[0].set_ylim(-.005,.11)
axes[1].set_ylabel('Carrier displacement after 1 ms (nm)');axes[1].set_yscale('log')
fig.suptitle('160 kg lumped load; 69.60 mm effective reel radius\nRequired static brake torque: about 109.52 N m; pre-attached receiver')
a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=150)
