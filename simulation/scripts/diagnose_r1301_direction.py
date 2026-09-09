"""Inspect the retained failed Newton direction without changing the solver."""
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_monolithic_coulomb import evaluate_state,contact_scaling,contact_values
from simulation.scripts.r13_monolithic_jacobian import jacobian
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


def main():
    output=ROOT/'simulation/results/r1301-direction-v2'
    if output.exists(): raise ValueError('Refusing overwrite')
    before=manifest()
    report=json.loads((ROOT/'simulation/results/r13-certified-cold-retry-mesh128/summary.json').read_bytes())
    row=report['rows'][1]; f=next(f for f in json.loads((ROOT/'simulation/results/r13-prepared-40N-three-mesh-family/summary.json').read_bytes())['rows'] if f['mesh']==128)
    rest=np.array(f['reference_lengths']); initial=np.array(f['positions']); mass=np.zeros(len(initial))
    mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
    external=np.zeros_like(initial); external[-1]=40.*(initial[-1]-initial[-2])/np.linalg.norm(initial[-1]-initial[-2])
    model=Model(rest,mass,pinned=(0,),external_forces=external)
    x=np.array(row['final_positions']); v=np.array(row['final_velocity']); dt=row['dt']; omega=row['omega']
    torque=report['amplitude_Nm']*np.sin(np.pi*(len(row['trace'])+1)*dt/row['duration'])**2
    inverse=1/mass; inverse[0]=0.; pinned=np.zeros(len(mass),dtype=bool); pinned[0]=True
    rho=contact_scaling(x,rest,inverse,model.inertia,model.stiffness,model.radius)
    def fun(z): return evaluate_state(z,x,v,rest,mass,inverse,model.inertia,model.ea,model.stiffness,model.radius,model.mu,external,pinned,rho,dt,torque,omega)[0]
    witness=row['failure_witness']; z=np.array(witness['iterate']); direction=np.array(witness['correction']); residual=fun(z)
    J=jacobian(fun,z,x,dt,rest,model.radius,model.stiffness,model.inertia,rho,pinned=pinned,inverse=inverse,mu=model.mu)
    expected=J@direction; rows=[]
    for scale in [1.,.1,.01,.001,1e-4,1e-5,1e-6]:
        actual=(fun(z+scale*direction)-residual)/scale
        difference=actual-expected; index=int(np.argmax(abs(difference)))
        rows.append(dict(scale=scale,norm=float(np.linalg.norm(fun(z+scale*direction))),derivative_error=float(np.max(abs(difference))),
                         index=index,actual=float(actual[index]),predicted=float(expected[index])))
    columns=[]
    for h in [1e-5,1e-6,1e-7,1e-8,1e-9]:
        jj=jacobian(fun,z,x,dt,rest,model.radius,model.stiffness,model.inertia,rho,relative_step=h,pinned=pinned,inverse=inverse,mu=model.mu)
        columns.append(dict(relative_step=h,directional_difference=float(np.max(abs(jj@direction-expected)))))
    idx=rows[-1]['index']; n=x.size; edge=(idx-n)//3; count=len(x)
    branch=[]
    for scale in [0.,1e-4,1.]:
        zz=z+scale*direction; velocity=zz[:n].reshape(count,3).copy(); velocity[pinned]=0.
        new=x+dt*velocity; weights,normal,pressure=contact_values(new[edge],new[edge+1],rest[edge],model.stiffness,model.radius)
        point=weights[0]*new[edge]+weights[1]*new[edge+1]; arm=np.array([-point[1],point[0],0.])
        relative=weights[0]*velocity[edge]+weights[1]*velocity[edge+1]-zz[2*n+1]/model.radius*arm
        q=zz[n:2*n].reshape(count,3)[edge]; proposed=q-relative; proposed-=normal*np.dot(normal,proposed)
        branch.append(dict(scale=scale,edge=edge,n=n,length=float(np.linalg.norm(proposed)),bound=float(model.mu*pressure*dt/rho[edge]),pressure=float(pressure)))
    result=dict(branch=branch,initial_norm=float(np.linalg.norm(residual)),witness_difference=float(np.max(abs(residual-np.array(witness['residual'])))),
                directions=rows,jacobian_steps=columns,source_manifest=before,sources_unchanged=before==manifest())
    output.mkdir(); (output/'summary.json').write_text(dumps(result)); print(dumps({k:v for k,v in result.items() if k!='source_manifest'}))


if __name__=='__main__': main()
