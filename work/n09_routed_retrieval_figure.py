"""Plot actual saved baseline samples; no synthetic replay or motion scaling."""
from pathlib import Path
import hashlib,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    source=Path('work/n09-routed-retrieval-campaign-v3/base16.json');r=json.loads(source.read_text())
    if not r['completed'] or not r['development_passed']:raise ValueError('Complete development trace required')
    out=Path('work/n09-routed-retrieval-figure-v2');out.mkdir(exist_ok=False)
    t=np.array([s['time_s'] for s in r['uniform_samples']]);rows=[s['outputs'] for s in r['uniform_samples']]
    get=lambda key:np.array([row[key] for row in rows])
    fig,axs=plt.subplots(3,1,figsize=(10,8),sharex=True)
    fig.subplots_adjust(left=.12,right=.97,top=.88,bottom=.17,hspace=.30)
    fig.suptitle('Actual routed lift / stop / short hold',x=.12,ha='left',fontsize=18)
    fig.text(.12,.918,'Provisional baseline • 120 kg person + 46.25 kg equipment • numerical comparisons pending',fontsize=10)
    axs[0].plot(t,(get('person_position_1')-get('person_position_1')[0])*1000,label='Person rise',lw=2)
    axs[0].axhline(50,color='.45',ls='--',lw=1,label='50 mm target');axs[0].set_ylabel('Rise (mm)');axs[0].legend(loc='upper left')
    axs[1].plot(t,abs(get('current_A')),color='#b04b26',lw=2);axs[1].set_ylabel('Motor current\nmagnitude (A)')
    axs[2].plot(t,get('receiver_force_norm_N')/1000,label='Receiver resultant',lw=2)
    axs[2].plot(t,get('guide_force_norm_N')/1000,label='Guide resultant',lw=2,ls='--');axs[2].set_ylabel('Load (kN)');axs[2].legend(loc='center left')
    axs[2].set_xlabel('Simulation time (s)')
    for ax in axs:
        ax.grid(alpha=.2);ax.set_xlim(t[0],t[-1])
        for mark in (1.,5.,5.6):ax.axvline(mark,color='.65',lw=.8)
    for x,label in ((.5,'Preload'),(3.,'Lift and settle'),(5.3,'Brake\ntransfer'),(5.9,'Isolated\nhold')):
        axs[0].text(x,1.025,label,transform=axs[0].get_xaxis_transform(),ha='center',va='bottom',fontsize=9)
    fig.text(.12,.045,'Ideal spool inlet; external transverse/attitude guides; assumed rope/contact parameters.\nNot launch-to-retrieval, free-suspension stability, a physical spool route, or human-use validation.',fontsize=10)
    fig.savefig(out/'motion.png',dpi=150);fig.savefig(out/'motion.svg')
    (out/'provenance.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),scope=__doc__),indent=2))


if __name__=='__main__':main()
