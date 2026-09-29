"""Saved direct-route results only: no animation, extrapolation or rescaling."""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh figure output required')
    raw=args.input.read_bytes();r=json.loads(raw)
    if not all(r.get(k) is True for k in ('completed','development_passed','energy_passed','sources_unchanged')):raise ValueError('Complete unchanged development trace required')
    t=np.array([s['time_s'] for s in r['uniform_samples']]);rows=[s['outputs'] for s in r['uniform_samples']]
    get=lambda k:np.array([s[k] for s in rows]);events=r['events']
    if not len(t) or t[0]!=0 or abs(t[-1]-r['duration_s'])>1e-9:raise ValueError('Whole observation clock required')
    fig,axs=plt.subplots(4,1,figsize=(10,10),sharex=True)
    fig.subplots_adjust(left=.12,right=.97,top=.86,bottom=.17,hspace=.28)
    fig.suptitle('Physical cable route: supported lift, brake transfer and hold',x=.12,ha='left',fontsize=15)
    fig.text(.12,.927,'120 kg person + 52.70 kg equipment | actual saved trajectory | refinement qualification separate',fontsize=10)
    for key,label,style in [('person_position_1','Person','-'),('carrier_position_1','Equipment','--')]:
        vals=get(key);axs[0].plot(t,(vals-vals[0])*1000,label=label,ls=style,lw=2)
    axs[0].axhline(50,color='.4',lw=1,ls=':',label='50 mm target');axs[0].set_ylabel('Vertical rise (mm)');axs[0].legend(loc='upper left',ncol=3,fontsize=9)
    axs[1].plot(t,abs(get('current_A')),color='#a55222');axs[1].set_ylabel('Motor current\nmagnitude (A)')
    axs[2].plot(t,get('receiver_force_norm_N')/1000,label='Receiver');axs[2].plot(t,get('guide_force_norm_N')/1000,label='Guide',ls='--');axs[2].set_ylabel('Load (kN)');axs[2].legend(loc='center left',ncol=2)
    axs[3].plot(t,get('guide_angle_rad')-get('guide_angle_rad')[0],color='#6350a0');axs[3].set_ylabel('Guide rotation (rad)');axs[3].set_xlabel('Simulation time (s)')
    isolation=next(e['time_s'] for e in events if e['event']=='drive_isolated')
    for ax in axs:
        ax.grid(alpha=.2);ax.set_xlim(0,t[-1])
        for x in (1.,5.,isolation):ax.axvline(x,color='.7',lw=.8)
        ax.axvspan(isolation,t[-1],color='#83a684',alpha=.14)
    for x,label in ((.5,'Preload'),(3.,'Lift and settle'),(5.3,'Brake\ntransfer'),((isolation+t[-1])/2,'Isolated\nhold')):
        axs[0].text(x,1.045,label,transform=axs[0].get_xaxis_transform(),ha='center',va='bottom',fontsize=9)
    fig.text(.12,.055,'Support boundary: equipment and person cannot rotate or move sideways; vertical motion is free.\nFinite guide, moving carriage and wound-rope mass are modeled. Rope/contact inputs are assumed.\nThis short case does not establish free-suspension stability, launch, endurance or human-use safety.',fontsize=10)
    args.output.mkdir(parents=True);fig.savefig(args.output/'motion.png',dpi=150);fig.savefig(args.output/'motion.svg')
    (args.output/'provenance.json').write_text(json.dumps(dict(source=str(args.input.resolve()),sha256=hashlib.sha256(raw).hexdigest(),scope=__doc__),indent=2),encoding='utf-8')


if __name__=='__main__':main()
