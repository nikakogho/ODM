"""Actual saved supported motion; no extrapolation across absent trajectories."""
from pathlib import Path
import json,hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    paths=[Path('work/n09-direct-retrieval-campaign-v3/base16/base16.json'),Path('work/n09-long-hold-v1-base/summary.json')]
    a,b=[json.loads(p.read_text()) for p in paths]
    if not a['development_passed'] or not b['passed'] or a['final_state']!=b['initial_state']:raise ValueError('Complete exact physical-state join required')
    out=Path('work/n09-extended-hold-figure-v1')
    if out.exists():raise ValueError('Fresh figure required')
    rows=a['uniform_samples']+b['uniform_samples'][1:];t=np.array([r['time_s'] for r in rows]);get=lambda key:np.array([r['outputs'][key] for r in rows])
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True);fig.subplots_adjust(left=.13,right=.97,top=.85,bottom=.15,hspace=.25)
    fig.suptitle('Supported lift, stop and ten more seconds of holding',x=.13,ha='left',fontsize=15)
    fig.text(.13,.915,'Saved simulation: 120 kg person + 52.70 kg equipment; time-refined hold passes',fontsize=10)
    rise=get('person_position_1');axes[0].plot(t,1000*(rise-rise[0]),label='Person');axes[0].axhline(50,color='.45',ls=':',label='50 mm target');axes[0].set_ylabel('Person rise (mm)');axes[0].legend(loc='lower right')
    axes[1].plot(t,get('receiver_force_norm_N')/1000,label='Receiver');axes[1].plot(t,get('guide_force_norm_N')/1000,ls='--',label='Guide');axes[1].set_ylabel('Load (kN)');axes[1].legend(loc='center right')
    hold=t>=6.2-1e-9;axes[2].plot(t[hold],1000*get('person_velocity_1')[hold],label='Person during extension')
    axes[2].axhline(5,color='.5',ls=':',label='Existing speed limit (±5 mm/s)');axes[2].axhline(-5,color='.5',ls=':');axes[2].set_ylabel('Hold speed (mm/s)');axes[2].set_xlabel('Simulation time (s)');axes[2].legend(loc='upper right',fontsize=9)
    for ax in axes:
        ax.axvspan(6.2,t[-1],color='#498665',alpha=.1);ax.axvline(6.2,color='.55',lw=1);ax.grid(alpha=.2);ax.set_xlim(t[0],t[-1])
    axes[0].text(11.2,1.04,'Additional 10 s: motor isolated, brake holding',transform=axes[0].get_xaxis_transform(),ha='center',fontsize=10)
    fig.text(.13,.045,'The fixture prevents sideways motion and rotation; vertical motion remains free.\nThis does not show a free-wearable harness, launch, hot-brake endurance or physical validation.',fontsize=10)
    out.mkdir();fig.savefig(out/'hold.png',dpi=150);fig.savefig(out/'hold.svg')
    (out/'provenance.json').write_text(json.dumps(dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__),indent=2),encoding='utf-8')


if __name__=='__main__':main()
