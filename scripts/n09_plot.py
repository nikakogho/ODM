"""Saved-state scientific diagnostic; no invented geometry or UI trajectory."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts import artifact_json,n09_compare


def run(first,second,output):
    if output.exists():raise ValueError('Fresh output required')
    a=json.loads(first.read_text());b=json.loads(second.read_text());comparison=n09_compare.compare(a,b)
    fig,axes=plt.subplots(2,2,figsize=(11,7),constrained_layout=True)
    colors=['#42637c','#ad6d19','#238375'];indices=[0,len(b['samples'])//2,len(b['samples'])-1]
    origin=np.array(b['samples'][0]['node_position_m'][0])
    for color,index in zip(colors,indices):
        row=b['samples'][index];p=np.array(row['node_position_m'])-origin
        for ax,component in ((axes[0,0],1),(axes[0,1],2)):
            ax.plot(p[:,0],100*p[:,component],color=color,label=f"t = {row['time_s']:.2f} s")
            ax.plot(p[-1,0],100*p[-1,component],'o',color=color,markersize=4)
    for ax,label in ((axes[0,0],'Y'),(axes[0,1],'Z')):
        ax.set(xlabel='Distance from fixed outlet X [m]',ylabel=f'{label} offset from outlet [cm]',title=f'{b["cells"]}-element cable: X–{label} projection')
        ax.legend(fontsize=9);ax.grid(alpha=.2)
    times=np.array([r['time_s'] for r in b['samples']])
    for case,color,style in ((a,colors[0],'--'),(b,colors[2],'-')):
        force=np.linalg.norm([r['endpoint_cable_force_N'] for r in case['samples']],axis=1)
        axes[1,0].plot(times*1000,force,color=color,linestyle=style,label=f"{case['cells']} elements")
    axes[1,0].set(xlabel='Time [ms]',ylabel='Endpoint cable force [N]',title='Actual port force, not segment tension');axes[1,0].legend();axes[1,0].grid(alpha=.2)
    error=np.linalg.norm(np.array([r['endpoint_velocity_m_s'] for r in a['samples']])-np.array([r['endpoint_velocity_m_s'] for r in b['samples']]),axis=1)
    axes[1,1].plot(times*1000,error*1000,color=colors[0]);axes[1,1].axhline(5.,color='#ad6d19',linestyle='--',label='5 mm/s comparison budget')
    axes[1,1].set(xlabel='Time [ms]',ylabel='Endpoint velocity difference [mm/s]',title=f"{a['cells']} versus {b['cells']} elements");axes[1,1].legend();axes[1,1].grid(alpha=.2)
    fig.suptitle('N09 curved payout diagnostic — provisional viscosity 20 N s',fontsize=15)
    fig.supxlabel('Axes scaled independently. Fixed carrier/person; free tip and spool. Not a full mission or measured rope.',fontsize=10)
    output.mkdir(parents=True)
    for extension in ('png','svg'):fig.savefig(output/f'curved-cable.{extension}',dpi=160)
    plt.close(fig)
    receipt=dict(sources={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in (first,second,Path(__file__))},comparison=comparison,
        scope='Saved-state diagnostic of one damped fixture; no hardware or full-N09 qualification')
    (output/'summary.json').write_text(artifact_json.dumps(receipt),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--first',type=Path,required=True);p.add_argument('--second',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.first,a.second,a.output)
