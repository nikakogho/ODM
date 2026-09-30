"""Saved-state scientific figure; no new simulated trajectory."""
import argparse
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def run(directories,output):
    if output.exists():raise ValueError('Fresh figure output required')
    docs=[json.loads((p/'summary.json').read_bytes()) for p in directories]
    if len(docs)!=2 or not all(d['passed'] for d in docs) or docs[1]['prior']!=docs[0]['final']:
        raise ValueError('Actual two-cycle passing continuous chain required')
    rows=docs[0]['samples']+docs[1]['samples'][1:]
    t=np.array([r['time_s'] for r in rows]);origin=rows[0]['paid_length_m']
    if not np.all(np.diff(t)>0):raise ValueError('Strictly ordered absolute sample clocks required')
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
    axes[0].plot(t,[r['paid_length_m']-origin for r in rows],label='Paid line',color='#156a91',lw=2)
    body0=rows[0]['payload_down_m'];axes[0].plot(t,[r['payload_down_m']-body0 for r in rows],label='120 kg payload',color='#af5b16',lw=1.4,ls='--')
    axes[0].set_ylabel('Downward travel (m)');axes[0].legend(loc='upper right',frameon=False)
    cap=docs[0]['model']['thermal']['capacity_J_K'][0]
    axes[1].plot(t,[(r['thermal_energy_J'][0]-rows[0]['thermal_energy_J'][0])/cap for r in rows],color='#156a91',lw=2)
    axes[1].set_ylabel('Motor temperature\nrise (K, model)')
    axes[2].plot(t,[r['pneumatic_state'][6]*1000 for r in rows],color='#156a91',lw=2)
    axes[2].set_ylabel('Cumulative air\nexhaust (g)');axes[2].set_xlabel('Absolute simulation time (s)')
    join=docs[1]['initial']['drive']['time']
    for ax in axes:
        ax.axvline(join,color='.45',lw=1,ls=':');ax.grid(alpha=.2);ax.set_xlim(t[0],t[-1])
    axes[0].text(.12,.94,'DESCEND',transform=axes[0].transAxes,ha='center',va='top')
    axes[0].text(.70,.94,'RETRIEVE',transform=axes[0].transAxes,ha='center',va='top')
    fig.suptitle('Two service cycles, one continuous physical state\nSupported one-line model; ideal clutch; refinement of retrieval pending',fontsize=14)
    output.mkdir(parents=True);fig.savefig(output/'continuous-cycles.png',dpi=150);plt.close(fig)
    result=dict(samples=len(rows),inputs={str(p/'summary.json'):hashlib.sha256((p/'summary.json').read_bytes()).hexdigest() for p in directories},
        figure_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='Saved normal-run observations only, not a new physics or hardware qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8');return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directories',nargs=2,type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(run(a.directories,a.output))
