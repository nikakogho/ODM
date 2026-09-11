"""Saved reel displacement versus actual load motion; explicit profile changes."""
import argparse,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reel-only',type=Path,required=True);p.add_argument('--body-aware',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh image required')
    fig,axes=plt.subplots(2,2,figsize=(11,7),layout='constrained')
    for column,path,title in ((0,a.reel_only,'Reel-speed controller: 0.1 s ramp'),(1,a.body_aware,'Body-aware controller: 0.2 s ramp')):
        rows=json.loads(path.read_text())['trace'];t=[x['time'] for x in rows];position,speed=axes[:,column]
        position.plot(t,[1000*x['body_height'] for x in rows],label='Actual load rise');position.plot(t,[1000*(1-x['paid_length']) for x in rows],'--',label='Material reeled in')
        speed.plot(t,[x['body_vertical_speed'] for x in rows],label='Actual load speed');speed.plot(t,[-x['payout_speed'] for x in rows],'--',label='Material retrieval speed')
        if column==1:
            position.plot(t,[1000*x['reference_height'] for x in rows],':',color='.3',label='Body reference');speed.plot(t,[x['reference_speed'] for x in rows],':',color='.3',label='Body reference')
        position.set_title(title);position.set_ylabel('Displacement (mm)');speed.set_ylabel('Speed (m/s)')
        for ax in (position,speed):ax.set_xlabel('Simulation time (s)');ax.grid(alpha=.2);ax.legend(fontsize=9)
    fig.suptitle('160 kg translating load with compliant receiver\nDifferent profiles, not a matched ablation; assumed parameters, not hardware validation',fontsize=11);a.output.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.output,dpi=150)
