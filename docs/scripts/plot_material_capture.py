"""Plot saved fixture states, without generating or changing physical data."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reports',nargs='+',type=Path)
    p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
    for path in a.reports:
        data=json.loads(path.read_text());frames=data['frames']
        if not frames:raise ValueError('Saved frames required')
        t=np.array([f['time'] for f in frames]);label=path.parent.name
        axes[0,0].plot(t,[f['tension'] for f in frames],label=label,lw=1)
        axes[0,1].plot(t,[f['speed'] for f in frames],label=label,lw=1)
        axes[1,0].plot(t,[f['paid'] for f in frames],label=label,lw=1)
        nodes=np.array(frames[-1]['nodes'])
        axes[1,1].plot(nodes[:,0],1000*nodes[:,1],'.-',label=label,lw=1)
    axes[0,0].axhspan(98,102,color='grey',alpha=.2,label='Quiet-load band: 98–102 N')
    axes[0,1].axhspan(-.01,.01,color='grey',alpha=.2)
    labels=[('Time (s)','Hook-end elastic tension (N)'),('Time (s)','Payout speed (m/s)'),
            ('Time (s)','Deployed reference length (m)'),('World X (m)','World Y (mm)')]
    for ax,(x,y) in zip(axes.flat,labels):
        ax.set(xlabel=x,ylabel=y);ax.grid(alpha=.2)
    axes[1,1].set_title('Final cable geometry — transverse scale enlarged')
    axes[0,0].legend(fontsize=8)
    fig.suptitle('Continuous supported fixture — not an articulated person or hardware validation')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(a.output,dpi=150)
    plt.close(fig)


if __name__=='__main__':main()
