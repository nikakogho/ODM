"""Saved-state R13.a deformation and balance plots."""
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.tests.test_r13_body_cable import fixture
report=json.loads((ROOT/'results/r13a/summary.json').read_text())
fig,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
for mounted,color in ((False,'C0'),(True,'C1')):
    rows=[r for r in report['rows'] if r['mounted']==mounted]; model,state=fixture(mounted)
    initial=np.asarray(state.cable.positions); final=np.asarray(rows[-1]['cable_positions'])
    label='Mounted guide' if mounted else 'End connector'
    axes[0].plot(np.linspace(0,1,len(initial)),1000*np.linalg.norm(final-initial,axis=1),'o-',color=color,label=label)
    axes[1].loglog([r['dt'] for r in rows],[r['energy_error'] for r in rows],'o-',color=color,label=label)
axes[0].set(xlabel='Fraction along material cable',ylabel='Node displacement over 2 ms (mm)',title='Actual state change, not exaggerated geometry')
axes[1].set(xlabel='Timestep (s)',ylabel='Whole-system energy residual (J)',title='Joint constraint work accounted separately')
for a in axes: a.grid(alpha=.3); a.legend()
fig.suptitle('R13.a body–cable bridge only — no integrated drive or payout yet')
fig.savefig(ROOT/'results/r13a/body-cable-checks.png',dpi=150)
