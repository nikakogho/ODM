"""Static scientific figure from saved diagnostic outputs, no new dynamics."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt


def render(nominal,stiff,output):
    if output.exists():raise ValueError('Fresh output required')
    paths=[nominal/f'long_line_launch-{n}.json' for n in (1,32)]+[stiff/f'abrupt_stop-{n}.json' for n in (1,8,16,32)]
    A,B,*stops=[json.loads(p.read_text(encoding='utf-8')) for p in paths]
    t=np.array([r['time_s'] for r in A['samples']])*1000
    va=np.array([r['endpoint_velocity_m_s'] for r in A['samples']]);vb=np.array([r['endpoint_velocity_m_s'] for r in B['samples']])
    fa=np.array([r['endpoint_force_N'] for r in A['samples']]);fb=np.array([r['endpoint_force_N'] for r in B['samples']])
    velocity=np.linalg.norm(va[:,1]-vb[:,1],axis=-1);force=np.max(np.linalg.norm(fa-fb,axis=-1)/(2+.005*np.maximum(np.linalg.norm(fa,axis=-1),np.linalg.norm(fb,axis=-1))),axis=-1)
    peak=[max(r['extrema']['endpoint_force_N'])/1000 for r in stops]
    with plt.rc_context({'font.size':11,'axes.spines.top':False,'axes.spines.right':False}):
        fig,axs=plt.subplots(1,3,figsize=(13.5,4.2),layout='constrained')
        fig.suptitle('Cable detail can matter before motion looks different',fontsize=16)
        axs[0].plot(t,velocity,color='#176b93');axs[0].axhline(.005,color='#555555',ls='--',label='5 mm/s budget');axs[0].legend(frameon=False,loc='upper right')
        axs[0].set(title='Launch transient: 1 vs 32 elements',xlabel='Time (ms)',ylabel='Tip-velocity difference (m/s)',ylim=(0,None))
        axs[1].plot(t,force,color='#176b93');axs[1].axhline(1.,color='#555555',ls='--',label='Decision budget');axs[1].legend(frameon=False)
        axs[1].set(title='Same transient: endpoint force',xlabel='Time (ms)',ylabel='Force difference / allowed budget',ylim=(0,None))
        axs[2].bar(range(4),peak,color='#176b93',width=.6)
        for i,v in enumerate(peak):axs[2].text(i,v+.08,f'{v:.2f}',ha='center')
        axs[2].set(title='Stiff-stop peaks: NOT qualified',xlabel='Cable elements',ylabel='Peak endpoint force (kN)',xticks=range(4),xticklabels=['1','8','16','32'],ylim=(0,max(peak)*1.14))
        fig.supxlabel('Fixed-material diagnostic • stiff-stop estimates fail refinement • not hardware validation',fontsize=10)
        output.mkdir(parents=True);fig.savefig(output/'cable-detail.png',dpi=150);fig.savefig(output/'cable-detail.svg');plt.close(fig)
    receipt=dict(source_sha256={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        plotted_max_tip_velocity_difference_m_s=float(max(velocity)),plotted_max_force_budget_ratio=float(max(force)),stiff_stop_peaks_kN=peak,
        scope='Saved numerical data, not a new simulation or convergence certificate')
    (output/'summary.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(receipt);return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--nominal',type=Path,required=True);p.add_argument('--stiff',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();render(args.nominal,args.stiff,args.output)
