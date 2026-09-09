"""Plot retained physical-response evidence, without rerunning physics."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[2]
if __name__=='__main__':
    small=json.loads((ROOT/'simulation/results/r13-smooth-refined-leads/summary.json').read_text())['rows']
    large=json.loads((ROOT/'simulation/results/r13-smooth-refined-leads-large/summary.json').read_text())['rows']
    fig,axes=plt.subplots(1,2,figsize=(11,4.4),layout='constrained')
    for ax,rows,label in zip(axes,(small,large),('1 N total radial pulse','100 N total radial pulse')):
        for mesh,color in ((32,'#1769aa'),(64,'#b64e14')):
            row=next(r for r in rows if r['mesh']==mesh and r['dt']==.00025)
            ax.plot([r['time']*1000 for r in row['trace']],[r['maximum_displacement_m']*1e6 for r in row['trace']],label=f'{mesh} elements/turn + refined leads',color=color)
        ax.set(title=label,xlabel='Simulation time (ms)',ylabel='Largest cable displacement (micrometres)'); ax.grid(alpha=.2); ax.legend(fontsize=8)
    fig.suptitle('Fixed-cylinder prerequisite: refine the free leads as well as the wrap',fontsize=13)
    fig.savefig(ROOT/'simulation/results/r13-smooth-refined-leads-large/refinement.png',dpi=160)
