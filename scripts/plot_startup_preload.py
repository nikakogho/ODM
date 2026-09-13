"""Static scientific plot of saved actual startup states, no resimulation."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    fig,axes=plt.subplots(3,1,figsize=(9,8),sharex=True,layout='constrained')
    for filename,label,style in [('1.0-120.0.json','Nominal allowance','-'),('1.0-20.0.json','Insufficient-current case','--')]:
        r=json.loads((a.input/filename).read_text())['result'];rows=r['trace'];t=[1000*(x['time']-r['start_time']) for x in rows]
        for ax,key,scale in zip(axes,('brake_reaction','current','body_speed'),(1,1,1000)):
            ax.plot(t,[scale*abs(x[key]) for x in rows],style,label=label,lw=1.7)
        if r['release_time'] is not None:
            release=1000*(r['release_time']-r['start_time'])
            for ax in axes:ax.axvline(release,color='gray',ls=':',lw=1)
            axes[0].annotate('Brake released',xy=(release,0),xytext=(release+2,35),arrowprops=dict(arrowstyle='->'),fontsize=10)
    axes[0].set_ylabel('Brake reaction magnitude (N m)');axes[1].set_ylabel('Motor current magnitude (A)');axes[2].set_ylabel('Body speed (mm/s)');axes[2].set_xlabel('Time since startup began (ms)')
    axes[0].set_title('Startup: motor takes the load before brake release\nActual saved simulation; provisional parameters, not hardware validation')
    axes[0].legend(loc='upper right',fontsize=10)
    for ax in axes:ax.grid(alpha=.2);ax.set_ylim(bottom=0)
    a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=150)
