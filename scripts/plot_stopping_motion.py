"""Readable saved-state evidence for powered stopping, not animated guesses."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh image required')
    data=json.loads(a.input.read_text());rows=data['trace'];t=[x['time'] for x in rows]
    fig,axes=plt.subplots(3,1,figsize=(10,9),sharex=True,layout='constrained')
    axes[0].plot(t,[1000*x['body_height'] for x in rows],label='Actual body rise')
    axes[0].plot(t,[1000*x['reference_height'] for x in rows],':',color='.3',label='Requested body rise')
    axes[0].plot(t,[1000*(1-x['paid_length']) for x in rows],'--',label='Cable reeled in')
    axes[0].set_ylabel('Displacement (mm)')
    axes[1].plot(t,[1000*x['body_vertical_speed'] for x in rows],label='Actual body speed')
    axes[1].plot(t,[-1000*x['payout_speed'] for x in rows],'--',label='Cable retrieval speed')
    axes[1].plot(t,[1000*x['reference_speed'] for x in rows],':',color='.3',label='Requested body speed')
    axes[1].set_ylabel('Upward speed (mm/s)')
    axes[2].plot(t,[x['current'] for x in rows],label='Actual motor current')
    axes[2].set_ylabel('Current (A)');axes[2].set_xlabel('Simulation time (s)')
    for ax in axes:
        ax.axvline(.3,color='.5',linewidth=.8);ax.axvline(.5,color='.5',linewidth=.8)
        ax.axvspan(.6,.7,color='green',alpha=.08,label='Quiet assessment window')
        ax.grid(alpha=.2);ax.legend(fontsize=9,loc='best')
    axes[0].set_title('Accelerate 0–0.2 s; cruise to 0.3 s; decelerate to 0.5 s; powered hold')
    fig.suptitle('160 kg translating-load simulation: stopping still requires holding current\nAssumed hardware parameters; brake disabled; not rotating-harness validation',fontsize=12)
    a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=140)
