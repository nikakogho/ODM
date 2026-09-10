"""Diagnose backend disagreement with a shared clock and tiny perturbation."""
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from work import r09_compiled as fast
from work import r09_closed_reel_independent as ref

out=Path('work/r09-divergence-v1.json')
if out.exists():raise ValueError('Refusing overwrite')
files=list(Path('work').glob('*.py'));before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
m=ref.Model(cells=16,ea=6000.);a=fast.parameters(m);y=ref.initial(m,length=.1);q=y.copy();q[0]=np.nextafter(q[0],np.inf)
z=np.concatenate((np.zeros(6),y));clock=0.;count=0;rows=[];start=time.perf_counter()
def launch(m,y):return (350./.45*max(0.,.45-(y[2+3*m.cells-3]-.1)),0.,0.)
while clock<.6-1e-12:
    dt=min(5e-6,.045*(y[0]/m.cells)/(np.sqrt(m.ea/m.density)+abs(y[1])),.6-clock)
    y=ref.step(m,y,dt,hook_force=launch);q=ref.step(m,q,dt,hook_force=launch)
    k1=fast.launch_rhs(a,z,False);k2=fast.launch_rhs(a,z+dt*k1/2,False)
    k3=fast.launch_rhs(a,z+dt*k2/2,False);k4=fast.launch_rhs(a,z+dt*k3,False)
    z+=dt*(k1+2*k2+2*k3+k4)/6;clock+=dt;count+=1
    if count%5000==0 or clock>=.6-1e-12:
        dr=ref.evaluate(m,y,hook_force=launch)[0];dc=fast.launch_rhs(a,np.concatenate((np.zeros(6),y)),False)[6:]
        ids=[0,1,2+3*m.cells-3,2+6*m.cells-3]
        row=dict(time=clock,maximum_backend_difference=float(np.max(abs(z[6:]-y))),
                 maximum_reference_perturbation_difference=float(np.max(abs(q-y))),
                 instantaneous_derivative_difference=float(np.max(abs(dc-dr))),
                 backend_output_differences=(z[6:]-y)[ids].tolist(),reference_perturbation_output_differences=(q-y)[ids].tolist())
        rows.append(row);print(json.dumps(row),flush=True)
out.write_text(json.dumps(dict(rows=rows,elapsed_s=time.perf_counter()-start,steps=count,source_manifest=before,
                              sources_unchanged=before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                              scope='Diagnostic only; original backend gate remains unpassed'),indent=2))
