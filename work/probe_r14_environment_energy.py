"""Independent directional derivative of material/environment energy."""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from work import r14_closed_environment as w
from simulation.src.odm_sim.r30_winding_inputs import reference

rows=[]
for name in ('r14-closed-environment-half-step-v2','r14-closed-environment-32-v2'):
    report=json.loads((Path('work')/name/'summary.json').read_text());n=report['cells']
    m=w.drive.Model(w.drive.mechanical.Model(cells=n,ea=6000.),w.drive.electrical.from_inputs(reference()),'compiled')
    e=w.Environment();y=np.array(report['final_state']['mechanical'])
    fh,fb,loss,potential=w.evaluate(e,m,y,True)
    dy,row=w.drive.material(m,y,hook_force=fh,body_force=fb)
    def energy(z):return w.drive.material(m,z)[1]['accounted']+z[-1]+w.evaluate(e,m,z,True)[3]
    # No drive torque in this diagnostic: its external power is consequently
    # absent on both sides. Derivative should equal minus environment heat if
    # the semidiscrete material/environment equations close exactly.
    residuals={str(h):(energy(y+h*dy)-energy(y-h*dy))/(2*h)+loss for h in (1e-6,1e-7,1e-8)}
    p=y[8:8+3*n].reshape(-1,3);v=y[8+3*n:8+6*n].reshape(-1,3)
    rows.append(dict(run=name,residual_w=residuals,minimum_axial_edge=float(np.min(np.diff(np.vstack((y[:3],p)),axis=0)[:,0])),
                     maximum_material_speed=float(np.max(np.linalg.norm(v,axis=1))),reel_speed=float(y[7])))
out=Path('work/r14-environment-energy-probe-v1.json')
if out.exists():raise ValueError('Refusing overwrite')
out.write_text(json.dumps(rows,indent=2));print(rows)
