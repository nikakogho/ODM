"""Render recorded benchmark evidence; no physics recomputed."""
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/stage_12a3/dynamic_benchmark'


def main():
    summary=json.loads((OUT/'summary.json').read_text()); history=json.loads((OUT/'time_histories.json').read_text())
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2})
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained')
    selected=[(8,.0001),(32,.0001),(128,.000025),(256,.00000625)]
    for n,dt in selected:
        rows=history[f'pickup_{n}_{dt}_taut_only_candidate']
        axes[0].plot([r['time_s'] for r in rows],[r['peak_tension_n'] for r in rows],label=f'{n} segments')
    axes[0].set(title='Slack pickup: refining the cable changes the transient',xlabel='Time (s)',ylabel='Largest segment tension (N)')
    axes[0].legend(fontsize=9)
    meshes=[(8,.0001),(16,.0001),(32,.0001),(64,.00005),(128,.000025),(256,.0000125)]
    rows=[next(r for r in summary['pickup_runs'] if r['segments']==n and r['dt_s']==dt and r['force_law']=='taut_only_candidate') for n,dt in meshes]
    axes[1].plot([r['segments'] for r in rows],[r['peak_tension_n'] for r in rows],'o-')
    axes[1].set_xscale('log',base=2); axes[1].set_xticks([8,16,32,64,128,256],labels=['8','16','32','64','128','256'])
    axes[1].set(title='Small timestep error is not mesh convergence',xlabel='Cable segments',ylabel='Peak over all physics steps (N)')
    for r in rows: axes[1].annotate(f"{r['peak_tension_n']:.2f}",(r['segments'],r['peak_tension_n']),xytext=(0,9),textcoords='offset points',ha='center',fontsize=9)
    lo=min(r['peak_tension_n'] for r in rows); hi=max(r['peak_tension_n'] for r in rows); axes[1].set_ylim(lo-1,hi+1.5)
    fig.suptitle('Fixed-material toy cable — no person, capstan feedback or payout',fontsize=15)
    caption=f"Finest mesh change: {100*summary['peak_mesh_difference_fraction']:.4f}% | Finest timestep change: {100*summary['peak_time_difference_fraction']:.4f}% | {summary['status']}"
    fig.text(.5,-.04,caption,ha='center',fontsize=10)
    path=OUT/'dynamic-cable-convergence.png'; fig.savefig(path,dpi=160,bbox_inches='tight'); plt.close(fig)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    manifest={'sources':{p.relative_to(ROOT).as_posix():sha(p) for p in (OUT/'summary.json',OUT/'time_histories.json',Path(__file__))},'figure_sha256':sha(path),'physics_recomputed':False}
    (OUT/'figure-source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__': main()
