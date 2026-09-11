"""Plot actual saved retrieval, stopping and brake-handover observations."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':11})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stopping',type=Path,required=True);p.add_argument('--handover',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh image required')
    stop=json.loads(a.stopping.read_text());hand=json.loads(a.handover.read_text())
    if not hand['ready_to_disconnect'] or abs(stop['trace'][-1]['time']-hand['start_time'])>1e-12:p.error('Complete contiguous handover required')
    rows=stop['trace']+hand['trace'];t=[x['time'] for x in rows];release=hand['release_time'];start=hand['start_time']
    fig,axes=plt.subplots(3,1,figsize=(10,8.5),sharex=True,layout='constrained')
    axes[0].plot(t,[1000*x['body_height'] for x in rows],label='Actual load rise')
    axes[0].plot([x['time'] for x in stop['trace']],[1000*x['reference_height'] for x in stop['trace']],':',color='.3',label='Requested rise')
    axes[0].set_ylabel('Rise (mm)')
    axes[1].plot(t,[1000*x['body_vertical_speed'] for x in rows],label='Actual body speed')
    axes[1].plot(t,[-1000*x['payout_speed'] for x in rows],'--',label='Cable retrieval speed');axes[1].set_ylabel('Upward speed (mm/s)')
    axes[2].plot(t,[abs(x['current']) for x in rows],label='Motor current magnitude');axes[2].set_ylabel('Current magnitude (A)')
    for ax in axes:
        ax.axvline(start,color='.4',linewidth=1);ax.axvline(release,color='.4',linewidth=1,linestyle=':')
        ax.axvspan(release,t[-1],color='green',alpha=.12,label='Brake-only hold')
        ax.grid(alpha=.2);ax.legend(fontsize=11,loc='best')
    axes[0].set_title(f'Brake engages at {start:.3f} s; clutch disconnects at {release:.4f} s',fontsize=11)
    axes[2].set_xlabel('Continuous simulation clock (s)')
    fig.suptitle('Lift → slow down → powered hold → transfer load to brake\n160 kg translating model; assumed components; not full 3D/hardware validation',fontsize=12)
    a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=140)
