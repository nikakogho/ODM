"""Actual saved control histories, including retained failed stopping traces."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.n10_absolute_schedule import Schedule


def run(output):
    if output.exists():raise ValueError('Fresh control figure required')
    paths=[Path('work')/name/'summary.json' for name in ('n10-uncompensated-adaptive-v1','n10-pi-descent-v2','n10-pi-inertia-descent-v1')]
    docs=[json.loads(p.read_bytes()) for p in paths];labels=['No loss correction (failed stop)','Integral, omitted rotor inertia (failed stop)','Integral + actual inertia estimate (single-run pass)']
    colors=['#766C7F','#B65B21','#006D77'];styles=['--',':','-'];fig,axes=plt.subplots(2,1,figsize=(10,7),sharex=True,layout='constrained')
    for d,label,color,style in zip(docs,labels,colors,styles):
        p=Schedule(**d['profile']);length=d['initial']['drive']['q'][6];rows=d['samples'];t=np.array([r['time_s'] for r in rows])
        error=np.array([r['paid_length_m']-p.target(float(r['time_s']),length,d['travel_m'])[0] for r in rows])*1000
        axes[0].plot(t,error,label=label,color=color,linestyle=style,lw=2.)
        axes[1].plot(t,[r['paid_speed_m_s']*1000 for r in rows],color=color,linestyle=style,lw=2.)
    for ax in axes:
        ax.axvspan(2.6,2.8,color='#9FAAA5',alpha=.15)
        ax.axvline(2.8,color='#555555',lw=1.)
        ax.grid(alpha=.18);ax.set_xlim(1.9,4.)
    axes[0].axhspan(-5,5,color='#006D77',alpha=.08);axes[1].axhspan(-10,10,color='#006D77',alpha=.08)
    axes[0].set_ylim(-14,14);axes[1].set_ylim(-25,25)
    axes[0].set_ylabel('Paid-length tracking error (mm)');axes[1].set_ylabel('Paid-line speed (mm/s)');axes[1].set_xlabel('Physical time (s)')
    axes[0].text(2.69,12.1,'Required stop window',ha='center',fontsize=10)
    axes[0].text(3.25,9.4,'Corrected trace continues\nthrough brake transfer and hold',fontsize=10)
    axes[0].legend(loc='lower right',fontsize=9)
    fig.suptitle('Same 120 kg service bench: correcting the controller, not the stop limits',fontsize=13)
    output.mkdir(parents=True);path=output/'controller-stop-comparison.png';fig.savefig(path,dpi=150);plt.close(fig)
    receipt=dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limits=dict(position_mm=5,speed_mm_s=10,window_s=[2.6,2.8]),scope='Late-motion close-up of saved data. Full stop gate also checks payload speed. Corrected single-run pass; refinement/retrieval not implied by this figure.')
    (output/'source.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(path)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
