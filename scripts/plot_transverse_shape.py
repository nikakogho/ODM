"""Plot retained spatial discrepancies without presenting them as valid physics."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.inspect_saved_shape import geometry,w


def plot(paths,output):
    fig,axes=plt.subplots(1,3,figsize=(14,4.5),layout='constrained')
    colors=('tab:blue','tab:orange','tab:green','tab:red')
    for path,color in zip(paths,colors):
        report=json.loads((path/('summary.json' if (path/'summary.json').exists() else 'failure.json')).read_text())
        mm=report['model']['mechanical'];m=w.Model(**{k:tuple(v) if isinstance(v,list) else v for k,v in mm.items()})
        frames=[f for f in json.loads((path/'frames.json').read_text()) if f['time']<=.401]
        times=[f['time'] for f in frames];shapes=[w.kinematics(m,np.asarray(f['q']))[3] for f in frames]
        axes[0].semilogy(times,[max(1e-12,geometry(p)['max_transverse_m']) for p in shapes],label=f'{m.cells} cells',color=color)
        i=int(np.argmin(abs(np.asarray(times)-.2)));p=shapes[i];delta=p-p[0];chord=delta[-1];fraction=delta@chord/(chord@chord);residual=delta-fraction[:,None]*chord
        for ax,coordinate in zip(axes[1:],(1,2)):
            ax.plot(fraction,residual[:,coordinate]*1000,'o-',color=color,markersize=3,label=f'{m.cells} cells, {times[i]:.6f} s')
    axes[0].set(xlabel='Saved time (s)',ylabel='Maximum distance from chord (m)',title='Sideways shape growth')
    for ax,name in zip(axes[1:],('Y','Z')):ax.set(xlabel='Projected fraction along endpoint chord',ylabel=f'{name} residual from chord (mm)',title=f'Cable shape near 0.2 s: {name}')
    for ax in axes:ax.grid(alpha=.2);ax.legend(fontsize=8)
    fig.suptitle('Unresolved mesh discrepancy — same provisional model, different cable resolution',fontsize=12)
    output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(output,dpi=150);plt.close(fig)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('paths',type=Path,nargs='+');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists() or len(a.paths)>4:p.error('Fresh output; up to four curves')
    plot(a.paths,a.output)
