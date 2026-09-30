"""Saved-state scientific plot; never extend a failed trajectory."""
import argparse,json,hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def plot(source,output):
    if output.exists():raise ValueError('Fresh output required')
    raw=source.read_bytes();doc=json.loads(raw);frames=doc['frames'];t=np.array([f['time_s'] for f in frames]);start=doc['initial']['drive']['q'][6]
    travel=np.array([f['paid_length_m']-start for f in frames]);u=np.clip(t-.4,0,1);target=doc['travel_m']*(10*u**3-15*u**4+6*u**5)
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
    fig.get_layout_engine().set(rect=(0,.09,1,.91))
    axes[0].plot(t,1000*travel,label='Simulated cable movement',color='#226e9d');axes[0].plot(t,1000*target,'--',label='Controller target',color='#555555')
    axes[0].set_ylabel('Paid-length change (mm)');axes[0].legend(loc='lower left')
    axes[1].plot(t,[f['payload_speed_m_s'] for f in frames],color='#226e9d');axes[1].axhline(0,color='#999999',lw=.7);axes[1].set_ylabel('Payload speed (m/s)\nnegative = upward')
    axes[2].plot(t,[f['current_A'] for f in frames],color='#226e9d');axes[2].set_ylabel('Motor current (A)');axes[2].set_xlabel('Physical simulation time (s)')
    for ax in axes:
        ax.grid(alpha=.2);ax.set_xlim(0,max(t))
        for boundary in (.2,.4,1.4,1.8,2.,2.3):
            if boundary<max(t):ax.axvline(boundary,color='#bbbbbb',lw=.7)
    fig.suptitle('Supported 120 kg service bench — '+('single-run checks pass' if doc['passed'] else 'NOT qualified'),fontsize=15)
    direction='retrieve' if doc['travel_m']<0 else 'descend'
    fig.text(.5,.02,f'Fixed winch; point payload; provisional parameters. Trace ends where the saved solve ends.\n0.2 s: release requested · 0.4–1.4 s: {direction} · 1.8 s: brake vent scheduled',ha='center',fontsize=10)
    output.mkdir(parents=True);fig.savefig(output/'motion.png',dpi=150,bbox_inches='tight');plt.close(fig)
    manifest=dict(input=str(source.resolve()),input_sha256=hashlib.sha256(raw).hexdigest(),plot_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),simulation_passed=doc['passed'],failure=doc['failure'],final_time_s=float(t[-1]))
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args();plot(args.source,args.output)
