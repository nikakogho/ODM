"""Plot saved sliding trajectories and discrete static-feasibility outcomes."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]; out=ROOT/'results/r13d-traction'
p=json.loads((out/'summary.json').read_text()); fig,axes=plt.subplots(1,3,figsize=(14,4.3))
for row in p['rows']:
    if row['failure']: continue
    trace=row['trace']; times=[t['time']*1000 for t in trace]
    axes[0].plot(times,[t['v'][14] for t in trace],label=f"rtol={row['rtol']:g}")
    axes[1].plot(times,[t['friction_heat']*1000 for t in trace])
axes[0].set(xlabel='time (ms)',ylabel='traction rotor speed (rad/s)',title='Slows down; not fully stopped'); axes[0].legend(fontsize=8)
axes[1].set(xlabel='time (ms)',ylabel='physical sliding heat (mJ)',title='Independent force-times-slip ledger')
loads=sorted(set(r['material_generalized_load_each'] for r in p['static_cases'])); brakes=sorted(set(r['brake_capacity'] for r in p['static_cases']))
grid=np.zeros((len(loads),len(brakes)))
for row in p['static_cases']: grid[loads.index(row['material_generalized_load_each']),brakes.index(row['brake_capacity'])]=row['feasible'][0]
axes[2].imshow(grid,cmap='RdYlGn',vmin=0,vmax=1,aspect='auto')
for i in range(len(loads)):
    for j in range(len(brakes)): axes[2].text(j,i,'feasible' if grid[i,j] else 'infeasible',ha='center',va='center',fontsize=8,color='black')
axes[2].set_xticks(range(len(brakes)),[str(b) for b in brakes]); axes[2].set_yticks(range(len(loads)),[str(x) for x in loads])
axes[2].set(xlabel='brake capacity (N m)',ylabel='manufactured material-coordinate load (N)',title='Separate static LP; not a person-load rating')
fig.suptitle('R13.d: sliding evolution and static feasibility are separate; hybrid transitions remain open')
fig.tight_layout(); fig.savefig(out/'traction-checks.png',dpi=150); plt.close(fig)
