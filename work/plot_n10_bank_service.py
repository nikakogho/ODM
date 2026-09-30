"""Source-bound scientific view of one actual supported bank service trace."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.n10_absolute_schedule import Schedule


def run(source,output,pair=None):
    if output.exists():raise ValueError('Fresh figure output required')
    output.mkdir();doc=json.loads(source.read_bytes())
    if not doc['passed'] or not all(doc['checks'].values()):raise ValueError('Complete passing normal trajectory required')
    paired=False
    if pair is not None:
        comparison=json.loads(pair.read_bytes())
        if not comparison['passed'] or not all(comparison['checks'].values()):raise ValueError('Passing temporal comparison required')
        # The comparison owns hashes for both source traces. Do not attach an
        # unrelated passing comparison to this displayed trajectory.
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        if digest not in comparison.get('inputs',{}).values():raise ValueError('Temporal comparison must bind this displayed trace')
        paired=True
    rows=doc['samples'];t=np.array([r['time_s'] for r in rows]);p=Schedule(**doc['profile']);start=rows[0]
    fig,axs=plt.subplots(4,1,figsize=(11,10),sharex=True,layout='constrained')
    fig.suptitle('Supported 120 kg payload: first independent-caliper service cycle',fontsize=16)
    fig.supxlabel('Time (s)')
    phases=[(0.,p.release,'Preload'),(p.release,p.motion_start,'Fill / release'),(p.motion_start,p.motion_end,'Move'),(p.motion_end,p.motor_stop,'Settle'),(p.motor_stop,doc['transfer']['unload_at_s'],'Apply brake'),(doc['transfer']['unload_at_s'],doc['transfer']['isolated_at_s'],'Unload'),(doc['transfer']['isolated_at_s'],doc['end_s'],'Isolated hold')]
    for ax in axs:
        ax.grid(alpha=.18);ax.set_xlim(t[0],doc['end_s'])
        for i,(left,right,_) in enumerate(phases):
            if i%2:ax.axvspan(left,right,color='gray',alpha=.08)
    for left,right,label in phases:
        axs[0].text((left+right)/2,1.04,label,ha='center',va='bottom',fontsize=8.5,transform=axs[0].get_xaxis_transform(),rotation=0 if right-left>.4 else 35)
    axs[0].plot(t,[r['payload_down_m']-start['payload_down_m'] for r in rows],label='Actual payload travel',color='#146e9b',lw=2)
    axs[0].plot(t,[p.target(float(x),0.,doc['travel_m'])[0] for x in t],label='Commanded travel',color='#333333',ls='--',lw=1.3)
    axs[0].set_ylabel('Downward travel (m)');axs[0].legend(loc='lower right')
    p0=doc['model']['caliper_bank']['supply']['caliper']['ambient_pressure'];psi=6894.757293
    for i,color,style in ((0,'#146e9b','-'),(1,'#e28b24','--'),(2,'#666666','-.'),(3,'#666666',':')):
        axs[1].plot(t,[(r['bank']['calipers'][i]['chamber_pressure_Pa']-p0)/psi for r in rows],label=f'Caliper {i+1} ({"active" if i<2 else "stowed"})',color=color,ls=style,lw=1.5)
    axs[1].plot(t,[(r['bank']['manifold_pressure_Pa']-p0)/psi for r in rows],label='Inlet / manifold',color='#8b287c',ls='--',lw=1.3)
    axs[1].axhline(85,color='#333333',ls=':',lw=1);axs[1].axhline(100,color='#a42424',ls=':',lw=1)
    axs[1].text(t[-1]-.02,86,'85 psi release',ha='right',fontsize=9);axs[1].text(t[-1]-.02,101,'100 psi maximum',ha='right',fontsize=9)
    axs[1].set_ylim(-5,111);axs[1].set_ylabel('Gauge pressure (psi)');axs[1].legend(loc='lower center',bbox_to_anchor=(.5,1.01),fontsize=9,ncol=3)
    axs[2].plot(t,[r['capacity_Nm'] for r in rows],color='#146e9b',lw=2)
    axs[2].set_ylabel('Available brake\ntorque (Nm)')
    axs[3].plot(t,[r['current_A'] for r in rows],color='#146e9b',lw=2);axs[3].axhline(0,color='#555555',lw=.7)
    axs[3].set_ylabel('Motor current (A)')
    verdict='Normal and tighter trajectories agree within all declared limits.' if paired else 'Normal trajectory only; temporal comparison not supplied.'
    fig.text(.5,-.070,'Fixed housing, one-cell cable, point payload, ideal clutch, exact-state reference control.\nBrake capacity counts two active calipers; it is not actual reaction torque.\n'+verdict+' Not hardware qualification.',ha='center',fontsize=10)
    path=output/'bank-service.png';fig.savefig(path,dpi=150,bbox_inches='tight');plt.close(fig)
    receipt=dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),generator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),figure_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),sample_count=len(rows),end_s=doc['end_s'],scope='Actual normal trajectory; no fabricated motion or interpolation of missing states')
    if paired:receipt.update(comparison=str(pair),comparison_sha256=hashlib.sha256(pair.read_bytes()).hexdigest())
    (output/'source.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--pair',type=Path);a=p.parse_args();run(a.source,a.output,a.pair)
