"""Plot saved storage-chain states; never infer rope payout from commands."""
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_storage_chain as m
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out=ROOT/'results/r13d-storage'; report=json.loads((out/'summary.json').read_text())
c=report['configuration']; model=m.Model(m.spatial.Model(**c['cable']),m.winding.Helix(**c['storage']),tuple(c['offset']),c['core_inertia'])
row=report['rows'][-1]; q=np.array(row['trace'][-1]['q']); r,_=m.spatial.rotation(q[9:12]); co=np.cos(q[16]); si=np.sin(q[16]); rz=np.array(((co,-si,0.),(si,co,0.),(0.,0.,1.)))
fig=plt.figure(figsize=(12,8)); ax=fig.add_subplot(221,projection='3d')
wound=np.array([q[3:6]+r@(np.array(model.storage_offset)+rz@m.winding.point(model.storage,float(s))[0]) for s in np.linspace(0,q[15],200)])
ax.plot(*wound.T,label='stored rope')
for func,label in ((m.feed_point,'feed'),(m.active_point,'active')):
    p=np.array([func(model,q,u)[0] for u in np.linspace(0,1,60)]); ax.plot(*p.T,label=label)
p=np.array([m.arc_point(model,q,u)[0] for u in np.linspace(0,1,60)]); ax.plot(*p.T,label='guide arc',linewidth=3)
ax.scatter(*q[3:6],color='black',s=25,label='carrier origin')
ax.set(xlabel='x (m)',ylabel='y (m)',zlabel='z (m)',title='Saved geometry, final state'); ax.set_zlim(-.1,.1); ax.legend(fontsize=7)
ax=fig.add_subplot(222,projection='3d'); ax.plot(*wound.T,color='tab:blue')
ax.scatter(*wound[-1],color='red',s=35,label='actual material exit'); ax.legend(fontsize=8)
ax.set(xlabel='x (m)',ylabel='y (m)',zlabel='z (m)',title='Storage detail: partial turns retained')
ax=fig.add_subplot(223)
for row in report['rows']:
    ax.plot([t['time']*1e3 for t in row['trace']],[t['energy_error'] for t in row['trace']],label=f"{row['dt']*1e6:g} us")
ax.set(xlabel='time (ms)',ylabel='energy residual (J)',title='Numerical error; constraint work tracked separately'); ax.legend()
ax=fig.add_subplot(224); trace=report['rows'][-1]['trace']; initial=trace[0]['q'][15]
ax.plot([t['time']*1e3 for t in trace],[(initial-t['q'][15])*1e3 for t in trace],label='released from storage')
ax.set(xlabel='time (ms)',ylabel='actual released material (mm)',title='Dynamic material state, not commanded payout'); ax.legend()
fig.suptitle('R13.d storage-chain reference — no traction/drive/body integration seal')
fig.tight_layout(); fig.savefig(out/'storage-chain.png',dpi=150); plt.close(fig)
