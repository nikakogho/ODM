"""Render saved finite-span exchange and refinement, no physics recomputed."""
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/stage_12a3/joined'


def main():
    data=json.loads((OUT/'summary.json').read_text()); samples=data['samples']; rows=data['refinements']
    fig,axes=plt.subplots(1,2,figsize=(11,4.3),layout='constrained')
    times=[s['time'] for s in samples]
    axes[0].plot(times,[s['left_mass'] for s in samples],label='Feed span')
    axes[0].plot(times,[s['right_mass'] for s in samples],label='Active span')
    axes[0].plot(times,[s['left_mass']+s['right_mass'] for s in samples],'k--',label='Total finite inventory')
    axes[0].set(title='Moving interface transfers mass, not creates it',xlabel='Time (s)',ylabel='Cable mass (kg)',ylim=(.08,.21))
    axes[0].legend(fontsize=8)
    axes[1].plot([r['cells_per_span'] for r in rows],[1e6*r['maximum_position_error'] for r in rows],'o-')
    axes[1].set_xscale('log',base=2); axes[1].set_xticks([16,32,64,128],labels=['16','32','64','128'])
    axes[1].set(title='Comparison with exact standing wave',xlabel='Cells per span',ylabel='Maximum position error (micrometres)')
    for ax in axes: ax.grid(alpha=.2)
    fig.suptitle('Two evolving taut spans: finite straight feed, not a physical reel')
    path=OUT/'finite-span-coupling.png'; fig.savefig(path,dpi=150); plt.close(fig)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'figure-manifest.json').write_text(json.dumps({'sources':{p.relative_to(ROOT).as_posix():sha(p) for p in (OUT/'summary.json',Path(__file__))},'figure_sha256':sha(path),'physics_recomputed':False},indent=2)+'\n')


if __name__=='__main__': main()
