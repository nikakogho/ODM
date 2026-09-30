"""Source-bound plot of actual consecutive supported PI service cycles."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scripts.n10_absolute_schedule import Schedule


def run(output):
    if output.exists():raise ValueError('Fresh figure output required')
    files=[Path('work')/n/'summary.json' for n in ('n10-pi-inertia-descent-v1','n10-pi-inertia-retrieve-v1','n10-pi-third-cycle-v1')]
    docs=[json.loads(p.read_bytes()) for p in files]
    if not all(d['passed'] and d['checks']['sources_unchanged'] for d in docs):raise ValueError('Accepted physical histories required')
    for a,b in zip(docs,docs[1:]):
        if a['final']!=b['prior']:raise ValueError('Actual all-state continuation required')
    output.mkdir();fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True,layout='constrained');origin=docs[0]['samples'][0]['paid_length_m']
    for i,d in enumerate(docs):
        rows=d['samples'];t=np.array([r['time_s'] for r in rows]);paid=np.array([r['paid_length_m'] for r in rows])-origin;p=Schedule(**d['profile']);length=rows[0]['paid_length_m']
        target=np.array([p.target(float(x),length,d['travel_m'])[0] for x in t])-origin
        axes[0].plot(t,paid,color='#145f94',lw=2,label='Actual paid line' if i==0 else None);axes[0].plot(t,target,'--',color='#555555',lw=1.2,label='Commanded target' if i==0 else None)
        axes[1].plot(t,[r['current_A'] for r in rows],color='#145f94',lw=1.6)
        for ax in axes:
            ax.axvspan(d['transfer']['isolated_at_s'],d['end_s'],color='#dce7e0',alpha=.7)
            if i:ax.axvline(d['start_s'],color='#aaaaaa',lw=.7)
        axes[0].text(d['start_s']+2,.46,('1  Lower','2  Retrieve','3  Lower again')[i],ha='center',fontsize=11)
    axes[0].set_ylim(-.025,.5);axes[0].set_ylabel('Paid line change (m)\npositive = lowering');axes[0].legend(loc='center right',fontsize=10)
    axes[1].set_ylabel('Motor current (A)');axes[1].set_xlabel('Unbroken simulation clock (s)');axes[1].set_xticks(np.arange(0,13,2));axes[1].set_title('Shaded: electrically isolated brake hold',loc='left',fontsize=10)
    for ax in axes:ax.grid(alpha=.15);ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Three continuous cycles: supported 120 kg bench',fontsize=15)
    fig.text(.5,-.035,'Ideal clutch; exact-state feedback; provisional parts. Not a free-wearer or hardware validation.',ha='center',fontsize=10)
    path=output/'three-cycles.png';fig.savefig(path,dpi=150,bbox_inches='tight');plt.close(fig)
    receipt=dict(inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),image_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),exact_parent_state_continuity=True)
    (output/'summary.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');return path


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(run(a.output))
