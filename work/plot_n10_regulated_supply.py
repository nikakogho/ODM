"""Source-bound scientific plot of saved supported actuator trajectories."""
import argparse,hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def run(parent,output):
    if output.exists():raise ValueError('Fresh figure output required')
    output.mkdir();files=[parent/(name+'-1e-08.json') for name in ('healthy','blocked-one','regulator-open')]
    files+=[parent/'summary.json',parent/'protocol.json',Path(__file__)]
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    summary=json.loads(files[3].read_bytes());protocol=json.loads(files[4].read_bytes())
    if not summary['passed'] or not summary['sources_unchanged']:raise ValueError('Numerically qualified parent required')
    rows=[json.loads(p.read_bytes()) for p in files[:3]];ambient=protocol['parameters']['caliper']['ambient_pressure']
    fig,axes=plt.subplots(3,1,figsize=(10,9),layout='constrained');blue='#176b91';red='#b64232';gray='#5b6064'
    for ax in axes:
        ax.spines[['top','right']].set_visible(False);ax.grid(alpha=.16);ax.set_xlabel('Time (s)')
    for row,color,style,label in ((rows[0],blue,'-','Healthy: each caliper'),(rows[1],red,'--','Blocked exhaust: affected caliper')):
        t=[r['time_s'] for r in row['samples']]
        axes[0].plot(t,[(r['calipers'][0]['chamber_pressure_Pa']-ambient)/1e5 for r in row['samples']],color=color,ls=style,label=label)
        axes[1].plot(t,[r['calipers'][0]['pad_force_N']/1000 for r in row['samples']],color=color,ls=style,label=label)
    axes[1].plot([r['time_s'] for r in rows[1]['samples']],[r['calipers'][1]['pad_force_N']/1000 for r in rows[1]['samples']],color=gray,ls=':',label='Blocked-exhaust case: other 3 calipers')
    for ax in axes[:2]:
        for cycle in range(3):ax.axvspan(cycle*3,cycle*3+1.5,color=gray,alpha=.07,zorder=-2)
        ax.set_xlim(0,9)
    axes[0].axhline(85*6894.757293/1e5,color=gray,ls=':',label='85 psi release condition')
    axes[0].axhline(100*6894.757293/1e5,color=gray,ls='-.',label='100 psi maximum')
    axes[0].set_ylabel('Chamber gauge pressure (bar)');axes[0].set_title('Three commanded cycles — shaded intervals command release',loc='left');axes[0].legend(fontsize=9,ncol=2,loc='lower right')
    axes[1].set_ylabel('Pad force per caliper (kN)');axes[1].set_title('A blocked exhaust traps pressure: the affected brake fails to reapply',loc='left');axes[1].legend(fontsize=9,loc='upper right')
    fail=rows[2]['samples'];t=[r['time_s'] for r in fail];pressure=[(r['calipers'][0]['chamber_pressure_Pa']-ambient)/1e5 for r in fail]
    axes[2].plot(t,pressure,color=red,label='Regulator stuck open');axes[2].axhline(100*6894.757293/1e5,color=gray,ls='-.')
    axes[2].plot(t[-1],pressure[-1],'o',color=red);axes[2].annotate(f'Simulation stops at limit\n{t[-1]:.3f} s',xy=(t[-1],pressure[-1]),xytext=(-125,-50),textcoords='offset points',arrowprops={'arrowstyle':'->','color':gray})
    axes[2].set_ylabel('Chamber gauge pressure (bar)');axes[2].set_title('Fail-open is unprotected — no continuation beyond the pressure limit',loc='left');axes[2].legend(loc='lower right',fontsize=9)
    fig.suptitle('Finite regulated supply: successful numerics, unresolved brake faults\nSupported actuator-only model; assumed regulator response; no person or disc',fontsize=13)
    fig.savefig(output/'regulated-supply.png',dpi=150);plt.close(fig)
    (output/'provenance.json').write_text(json.dumps(dict(sources=sources,parent_pass_is_numerical_only=True,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items())),indent=2),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.parent,a.output)
