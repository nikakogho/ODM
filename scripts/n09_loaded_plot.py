"""Static scientific comparison of two explicitly different saved scenarios."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--held',type=Path,required=True);p.add_argument('--released',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    rows=[json.loads(path.read_text()) for path in (args.held,args.released)]
    if any(not r['completed'] or not r['conservation_pass'] or not r['sources_unchanged'] for r in rows):raise ValueError('Complete accepted saved traces required')
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(3,1,figsize=(10,9),sharex=True,layout='constrained')
    labels=['Drum held: starts moving down at 0.5 m/s','Both holding paths removed: starts stationary']
    colors=['#2763a0','#c13b30'];styles=['-','--']
    for r,label,color,style in zip(rows,labels,colors,styles):
        frames=r['frames'];t=np.array([f['time_s'] for f in frames]);y=np.array([f['q'][-7] for f in frames]);speed=-np.array([f['v'][-7] for f in frames])
        force=np.array([f['outputs']['receiver_force_N'] for f in frames])/1000
        for ax,value in zip(axes,(y[0]-y,speed,force)):ax.plot(t,value,style,color=color,lw=2,label=f'{label} ({r["cells"]} elements)')
    axes[0].axhline(.15,color='#555555',lw=1,ls=':');axes[0].text(.005,.175,'0.15 m fault-descent limit',va='bottom')
    for ax,label in zip(axes,('Person displacement\n(m, downward positive)','Person speed\n(m/s, downward positive)','Receiver load magnitude\n(kN)')):
        ax.set_ylabel(label);ax.grid(alpha=.18);ax.margins(x=.02)
    axes[0].legend(loc='upper left',fontsize=10,frameon=False)
    axes[-1].set_xlabel('Simulation time (s)')
    fig.suptitle('Held drum versus loss of both holding paths\nDifferent starting conditions; guided-body simulation, not a human-use validation',fontsize=14)
    args.output.mkdir(parents=True);fig.savefig(args.output/'loaded-outcomes.png',dpi=160);fig.savefig(args.output/'loaded-outcomes.svg');plt.close(fig)
    receipt=dict(inputs={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in (args.held,args.released)},
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Saved-state illustration; different initial conditions, held16 and released8; no new qualification')
    (args.output/'summary.json').write_text(json.dumps(receipt,indent=2))
