"""Plot actual saved receiver unloading, with physical motion separate from load transfer."""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('input','parent-audit','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    c=json.loads(a.input.read_text());parent=json.loads(a.parent_audit.read_text())
    if not parent['passed']:p.error('Passing brake audit required')
    start=next(r for r in parent['cases'] if r['tolerance']==c['tolerance']);n=36+6*c['cells'];y=np.array(c['initial'])
    initial=dict(time=c['steps'][0]['time']-.005,clutch_reaction_Nm=start['clutch_reaction_Nm'],brake_reaction_Nm=start['brake_reaction_Nm'],current_A=y[n-12],person_speed=np.linalg.norm(y[n+9:n+12]),equipment_speed=np.linalg.norm(y[9:12]))
    rows=[initial,*c['steps']];t=[r['time'] for r in rows]
    fig,axes=plt.subplots(3,1,figsize=(9,8),sharex=True,layout='constrained')
    fig.suptitle('The brake takes the load; the person still moves',fontsize=15)
    for key,label,style in (('clutch_reaction_Nm','Clutch / motor path','--'),('brake_reaction_Nm','Brake','-')):
        axes[0].plot(t,[abs(r[key]) for r in rows],style,label=label,linewidth=2)
    axes[0].set_ylabel('Reaction magnitude (N m)');axes[0].legend(loc='center right')
    axes[1].plot(t,[r['current_A'] for r in rows],color='tab:purple',linewidth=2)
    axes[1].set_ylabel('Motor current (A)')
    for key,label,style in (('person_speed','Person','-'),('equipment_speed','Equipment','--')):
        axes[2].plot(t,[1000*r[key] for r in rows],style,label=label,linewidth=2)
    axes[2].axhline(1,color='.4',linestyle=':',label='Development translation threshold')
    axes[2].set_ylabel('Translation speed (mm/s)');axes[2].set_xlabel('Original simulation clock (s)');axes[2].legend(loc='upper right',fontsize=9)
    for ax in axes:ax.grid(alpha=.2);ax.set_xlim(t[0],t[-1])
    axes[0].set_title('Assumed 150 N m brake; 8 cable cells; electronics stay powered',fontsize=10)
    a.output.mkdir(parents=True);fig.savefig(a.output/'load-transfer.png',dpi=140);plt.close(fig)
    files=[a.input,a.parent_audit,Path(__file__)]
    (a.output/'manifest.json').write_text(json.dumps(dict(sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},scope='Saved simulation samples with straight connecting lines, not additional solver samples or hardware evidence.'),indent=2))
