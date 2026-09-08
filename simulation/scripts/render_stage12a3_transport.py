"""Plot saved transport verification, without recomputing physics."""
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/stage_12a3/transport'


def main():
    data=json.loads((OUT/'summary.json').read_text())
    fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    rows=data['refinements']
    for row in rows:
        n=row['cells']; axes[0].plot([(i+.5)/n for i in range(n)],row['profile'],label=f'{n} cells')
    row=rows[-1]; n=row['cells']
    axes[0].plot([(i+.5)/n for i in range(n)],row['exact'],'k--',label='Exact transport')
    axes[0].set(title='Transported inventory profile',xlabel='Reference coordinate (m)',ylabel='Strain-energy inventory (J/reference-m)')
    axes[0].legend(fontsize=8)
    axes[1].loglog([r['cells'] for r in rows],[r['l1_error'] for r in rows],'o-')
    axes[1].set(title='Refinement reduces transport smearing',xlabel='Number of cells',ylabel='Integrated absolute error (J)')
    for ax in axes: ax.grid(alpha=.2)
    fig.suptitle('Transport-only benchmark: no elastic-force or reel dynamics')
    path=OUT/'transport-convergence.png'; fig.savefig(path,dpi=150); plt.close(fig)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'figure-manifest.json').write_text(json.dumps({'sources':{p.relative_to(ROOT).as_posix():sha(p) for p in (OUT/'summary.json',Path(__file__))},'figure_sha256':sha(path),'physics_recomputed':False},indent=2)+'\n')


if __name__=='__main__': main()
