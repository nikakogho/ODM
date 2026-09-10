"""Plot retained winding-candidate states with explicit model boundaries."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    fig,axes=plt.subplots(2,2,figsize=(11,7),layout='constrained')
    for name,color,label in (('low-inertia','tab:blue','Candidate hardware inertia'),('high-inertia','tab:orange','10× hardware inertia')):
        row=json.loads((a.input/f'{name}-2e-05.json').read_text()); frames=row['frames']; dt=row['parameters']['dt']
        times=[f['tick']*dt for f in frames]
        axes[0,0].plot(times,[f['x'] for f in frames],color=color,label=label+' — projectile')
        axes[0,0].plot(times,[f['paid'] for f in frames],color=color,ls='--',label=label+' — paid length')
        axes[0,1].plot(times,[f['tension'] for f in frames],color=color,label=label)
        axes[1,0].plot(times,[1000*f['radius'] for f in frames],color=color,label=label)
        axes[1,1].plot(times,[f['transported_energy'] for f in frames],color=color,label=label)
    axes[0,0].set(title='Actual flight, overrun and retrieval',xlabel='Time (s)',ylabel='Position / paid length (m)')
    axes[0,0].axhline(3,color='black',lw=.8,ls=':',label='Receiver at 3 m'); axes[0,0].legend(fontsize=8)
    axes[0,1].set(title='Line tension: launch spike, slack, loaded hold',xlabel='Time (s)',ylabel='Line tension (N)')
    axes[0,1].axhline(100,color='black',lw=.8,ls=':',label='100 N benchmark target'); axes[0,1].legend(fontsize=8)
    axes[1,0].set(title='Drum radius changes with paid length',xlabel='Time (s)',ylabel='Effective radius (mm)')
    axes[1,1].set(title='Signed energy exported through material port',xlabel='Time (s)',ylabel='Transported kinetic energy (J)')
    for ax in axes.flat: ax.grid(alpha=.2)
    fig.suptitle('Winding-drum control-volume benchmark\nFixed fixture; not a 120 kg lifting or resolved free-rope prediction',fontsize=12)
    fig.savefig(a.output,dpi=150)

if __name__=='__main__': main()
