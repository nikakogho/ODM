"""Source-bound scientific figure of the actual combined-loss trace."""
import argparse
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def plot(source,oracle,output):
    if output.exists():raise ValueError('Fresh figure output required')
    d=json.loads(source.read_bytes());o=json.loads(oracle.read_bytes())
    if d['case']!='combined_loss' or not d['completed'] or not o['passed'] or o['source_manifest'].get(str(source))!=hashlib.sha256(source.read_bytes()).hexdigest():
        raise ValueError('Completed combined-loss trace and matching oracle required')
    rows=[r for r in d['samples'] if r['time_s']>=.78];t=np.array([r['time_s'] for r in rows])
    start=d['fault_join']['before']['drive']['q'];p=d['model']['mechanical']
    x=np.array([r['payload_down_m'] for r in rows]);length=np.array([r['paid_length_m'] for r in rows])
    tension=p['ea']*np.maximum((x-p['outlet'][0])/length-1.,0.)
    fig,axes=plt.subplots(2,1,figsize=(9,6.5),sharex=True,layout='constrained')
    fig.get_layout_engine().set(rect=(0,.08,1,.89))
    axes[0].plot(t,1000*(x-start[7]),label='Payload displacement',color='#176496')
    axes[0].plot(t,1000*(length-start[6]),'--',label='Drum-paid cable change',color='#754699')
    axes[0].axhline(0.,color='#999999',lw=.7)
    axes[0].set_ylabel('Change since fault (mm)\npositive = downward / payout')
    axes[0].legend(loc='upper left')
    axes[1].plot(t,tension/1000.,color='#176496')
    axes[1].set_ylabel('Axial line tension (kN)');axes[1].set_xlabel('Physical simulation time (s)')
    events=o['final']['events'];spans=[]
    for left,right in zip(events[::2],events[1::2]):
        if left['kind']!='slack' or right['kind']!='retension':raise ValueError('Alternating oracle crossings required')
        spans.append((o['start_s']+left['time_s'],o['start_s']+right['time_s']))
    for ax in axes:
        ax.axvline(.8,color='#555555',lw=1.,ls=':');ax.axvline(o['start_s'],color='#555555',lw=1.,ls='--')
        for left,right in spans:ax.axvspan(left,right,color='#d98a2b',alpha=.16)
        ax.grid(alpha=.2);ax.set_xlim(.78,1.3)
    axes[1].text(.805,1.02,'Power lost',transform=axes[1].get_xaxis_transform(),va='bottom',fontsize=10)
    axes[1].text(o['start_s']+.006,1.02,'Drum locked',transform=axes[1].get_xaxis_transform(),va='bottom',fontsize=10)
    for left,right in spans:axes[1].text((left+right)/2,.08,'Slack',ha='center',transform=axes[1].get_xaxis_transform(),fontsize=10)
    fig.suptitle('A locked drum does not mean a stopped payload',fontsize=15)
    fig.text(.5,.017,'120 kg point payload, fixed housing, undamped one-cell cable. NOT a settled-stop qualification.\nLines: saved 10 ms samples. Shading: independent post-lock zero-tension intervals.',ha='center',fontsize=10)
    output.mkdir(parents=True);fig.savefig(output/'post-loss-slack.png',dpi=150,bbox_inches='tight');plt.close(fig)
    manifest=dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,oracle)},plot_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),slack_intervals_s=spans)
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2,allow_nan=False),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('oracle',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();plot(a.source,a.oracle,a.output)
