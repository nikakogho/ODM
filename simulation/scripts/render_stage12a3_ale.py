"""Visualize saved coupled taut-wave benchmark, not an invented animation."""
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/stage_12a3/ale'


def main():
    data=json.loads((OUT/'summary.json').read_text())
    fig,axes=plt.subplots(1,2,figsize=(12,4.5),layout='constrained')
    for n in (32,128,512):
        r=next(r for r in data['waves'] if r['cells']==n and r['payout']==2)
        x=[-.58+(i+.5)*1.08/n for i in range(n)]
        axes[0].plot(x,[100*(l-1) for l in r['final_stretches']],label=f'{n} cells')
    axes[0].plot(x,[100*(l-1) for l in r['exact_stretches']],'k--',label='Exact elastic wave')
    axes[0].set(title='Elastic wave after active length grows by 8%',xlabel='Material coordinate (reference m)',ylabel='Strain (%)')
    axes[0].legend(fontsize=9)
    for payout,label in ((-2,'Retrieval'),(0,'Fixed material'),(2,'Payout')):
        rows=[r for r in data['waves'] if r['payout']==payout]
        axes[1].loglog([r['cells'] for r in rows],[100*r['numerical_energy_defect']/(.5*100*.003**2) for r in rows],'o-',label=label)
    axes[1].set(title='Numerical loss decreases with refinement',xlabel='Number of cells',ylabel='Loss / initial perturbation energy (%)')
    axes[1].set_xscale('log',base=2)
    axes[1].set_xticks([32,64,128,256,512],labels=['32','64','128','256','512'])
    axes[1].legend(fontsize=9)
    for ax in axes: ax.grid(alpha=.2)
    fig.suptitle('Coupled 1D taut cable: moving material grid, not a complete reel/person model')
    path=OUT/'ale-coupling.png'; fig.savefig(path,dpi=150); plt.close(fig)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'figure-manifest.json').write_text(json.dumps({'sources':{p.relative_to(ROOT).as_posix():sha(p) for p in (OUT/'summary.json',Path(__file__))},'figure_sha256':sha(path),'physics_recomputed':False},indent=2)+'\n')


if __name__=='__main__': main()
