"""Plot only saved simulation observations; no invented physical animation."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh image output required')
    files=('1e-08-1.0.json','1e-10-1.0.json','1e-08-0.5.json');labels=('Baseline','Tighter solver','Half controller step');styles=('-','--',':');fig,axes=plt.subplots(3,1,figsize=(9,8),sharex=True,layout='constrained')
    for filename,label,style in zip(files,labels,styles):
        r=json.loads((a.campaign/filename).read_text());rows=r['trace'];t=[x['time']*1000 for x in rows]
        for ax,key,scale in zip(axes,('current','gear_torque','payout'),(1.,1.,1000.)):ax.plot(t,[x[key]*scale for x in rows],style,label=label,linewidth=1.6)
    release=r['commands'][-1]['time']*1000
    for ax in axes:ax.axvline(release,color='.4',linewidth=1);ax.grid(alpha=.2)
    axes[0].set_title('Motor-to-brake handover: saved coupled-model results',loc='left');axes[0].set_ylabel('Motor current (A)');axes[0].legend(loc='lower right');axes[1].set_ylabel('Gearbox torque (N m)');axes[2].set_ylabel('Cable payout (mm)');axes[2].set_xlabel('Simulation time (ms)');axes[2].set_ylim(-.001,.001);axes[2].annotate('Clutch opens after sampled quiet dwell',xy=(release,0),xytext=(10,.0007),arrowprops=dict(arrowstyle='->',color='.3'));fig.suptitle('160 kg lumped load; translating model; assumed parts; not physical validation',fontsize=10)
    a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=150)
