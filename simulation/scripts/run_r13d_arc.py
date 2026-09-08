"""Arc material-map representation benchmark, not solved capstan traction."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_arc_material as m

out=ROOT/'results/r13d-arc'; out.mkdir(parents=True,exist_ok=True)
u=np.linspace(0,1,101); exact=10*np.exp(.3*3.14*u); rows=[]
for degree in (1,2,4,8):
    controls=m.fit_steady_tension(degree,.1,100.,10.,.3,3.14)
    values=[float(m.evaluate(controls,float(x),.1,100.)['tension']) for x in u]
    rows.append({'degree':degree,'controls':controls,'tension':values,'max_error':float(np.max(abs(np.array(values)-exact)))})
gates={'uniform_cannot_represent_gradient':rows[0]['max_error']>1.,'refinement':all(b['max_error']<.2*a['max_error'] for a,b in zip(rows,rows[1:])),
       'degree_8_error_under_1e_5_N':rows[-1]['max_error']<1e-5}
paths=(Path(__file__),ROOT/'src/odm_sim/r13_arc_material.py')
report={'checkpoint':'R13.d arc representation only','R13_complete':False,'solved_traction':False,'gates':gates,'passed':all(gates.values()),
        'rows':rows,'u':u.tolist(),'analytic_tension':exact.tolist(),'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
(out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(1,2,figsize=(11,4))
axes[0].plot(u,exact,'k--',label='specified analytic field')
for row in rows: axes[0].plot(u,row['tension'],label=f"degree {row['degree']}")
axes[0].set(xlabel='guide arc fraction',ylabel='tension (N)',title='Can the material map represent a tension gradient?'); axes[0].legend(fontsize=8)
axes[1].semilogy([r['degree'] for r in rows],[r['max_error'] for r in rows],'o-')
axes[1].set(xlabel='material-map polynomial degree',ylabel='maximum representation error (N)',title='Representation refinement, not a friction-solver result')
fig.suptitle('R13.d: nonuniform arc strain prerequisite — no holding/slip qualification')
fig.tight_layout(); fig.savefig(out/'arc-representation.png',dpi=150); plt.close(fig)
print(json.dumps({'passed':report['passed'],'errors':[r['max_error'] for r in rows]})); raise SystemExit(0 if report['passed'] else 1)
