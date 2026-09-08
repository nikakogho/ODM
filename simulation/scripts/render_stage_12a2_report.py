"""Static scientific plots from recorded Stage 12A-2 evidence only."""
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/stage_12a2/energy_ports'


def main():
    audit=json.loads((OUT/'summary.json').read_text())['audit']
    history=json.loads((OUT/'energy_time_history.json').read_text())
    accepted_dt=audit['accepted_maximum_dt_s']
    if not all(audit['acceptance'].values()): raise ValueError('cannot render a passing report for a failed campaign')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.15})
    blue,orange,green='#17628b','#cc6a1d','#187d5c'
    fig,axes=plt.subplots(2,2,figsize=(12.5,8),layout='constrained')
    fig.suptitle('Stage 12A-2: energy accounts are separated and checked',fontsize=17)
    ax=axes[0,0]
    for name,label,color in [('nominal','Nominal supported rise',blue),('dual_drive_power_loss','Drive-power loss at 2.5 s',orange)]:
        trace=history[f'{name}_{accepted_dt}']
        ax.plot([r['time_s'] for r in trace],[r['rise_m'] for r in trace],label=label,color=color)
    ax.axhline(.5,ls='--',color='#777777',lw=1,label='Requested nominal rise: 0.5 m')
    ax.set(title='Motion still comes from forces',xlabel='Time since supported start (s)',ylabel='Rise (m)')
    ax.legend(fontsize=8,loc='lower right')
    ax.annotate('About 61 mm overshoot remains',xy=(6.5,.56),xytext=(1.5,.63),arrowprops={'arrowstyle':'->','color':'#555555'},fontsize=9)
    ax.set_ylim(-.02,.72)
    ax=axes[0,1]
    trace=history[f'dual_drive_power_loss_{accepted_dt}']
    ax.plot([r['time_s'] for r in trace],[r['brake_work_j'] for r in trace],color=orange)
    ax.axvline(2.5,ls='--',color='#777777',lw=1)
    ax.set(title='Fault brake heat is tracked separately',xlabel='Time since supported start (s)',ylabel='Accumulated brake heat, both axes (J)')
    ax.text(.04,.94,'This heat belongs in the rotor account.\nDo not subtract it again from body/cable energy.',transform=ax.transAxes,va='top',fontsize=9)
    ax=axes[1,0]
    for name,color in [('nominal',blue),('dual_drive_power_loss',orange)]:
        rows=[r for r in audit['runs'] if r['name']==name]
        dt=[1000*r['dt_s'] for r in rows]
        for key,style,label in [('maximum_body_residual_j','o-','body/cable'),('maximum_interface_mismatch_j','s--','coupling')]:
            ax.loglog(dt,[r['energy'][key] for r in rows],style,color=color,label=f'{name.replace("dual_drive_power_loss","power loss")}: {label}')
    ax.set(title='Smaller time steps test numerical error',xlabel='Physics time step (ms; smaller is left)',ylabel='Maximum energy discrepancy (J)')
    ax.set_xticks([.25,.5,1.],labels=['0.25','0.5','1.0']); ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_ylim(2.5e-6,.15)
    ax.legend(fontsize=8,ncol=2,loc='upper center',bbox_to_anchor=(.5,-.22))
    ax.axhline(.02,color='#9d2020',ls=':',lw=1)
    ax.annotate('1 ms fault run rejected',xy=(1.,.03554),xytext=(.33,.075),fontsize=9,color='#9d2020',arrowprops={'arrowstyle':'->','color':'#9d2020'})
    ax.text(.26,.023,'0.02 J interface gate',fontsize=8,color='#9d2020')
    ax=axes[1,1]
    nominal=next(r for r in audit['runs'] if r['name']=='nominal' and r['dt_s']==accepted_dt)
    values=[nominal['energy'][k] for k in ('motor_friction_j','gearbox_loss_j','tail_work_j')]
    bars=ax.bar(['Motor friction\n(heat)','Gearbox loss\n(heat)','Tail boundary\n(input work)'],values,color=[orange,blue,green],width=.55)
    ax.bar_label(bars,labels=[f'{v:.2f} J' for v in values],padding=5)
    ax.set(title='Nominal heat losses and external tail work',ylabel='Accumulated energy (J)',ylim=(0,max(values)*1.35))
    fig.text(.5,-.025,'Already supported and attached: not continuous launch-to-stop. Reduced uncalibrated physics; no hardware or human-use validation.',ha='center',fontsize=10,color='#6a3a22')
    fig.savefig(OUT/'energy-ports-verification.png',dpi=160,bbox_inches='tight'); plt.close(fig)
    sources=[OUT/'summary.json',OUT/'energy_time_history.json',Path(__file__)]
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    manifest={'schema_version':1,'sources':{p.relative_to(ROOT).as_posix():sha(p) for p in sources},'figures':{'energy-ports-verification.png':sha(OUT/'energy-ports-verification.png')},'physics_recomputed':False}
    (OUT/'figure-source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__': main()
