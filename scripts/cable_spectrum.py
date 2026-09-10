"""Analytical taut-cable tangent stiffness and explicit stability screen.

Held chassis/rotor perturbations, variable deployed length and free cable nodes.
This is a linearized mechanical screen, NOT a controller/event accuracy bound.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
from scipy.linalg import eigvalsh
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments import variational_winding as w


def stiffness(m,q):
    q=np.asarray(q);w.validate(m,q);points=w.kinematics(m,q)[3];size=1+3*m.cells;matrix=np.zeros((size,size));h=q[6]/m.cells
    for i,edge in enumerate(np.diff(points,axis=0)):
        length=np.linalg.norm(edge)
        if length<=h*(1+1e-8):raise ValueError('Strictly taut differentiable spectral fixture required')
        normal=edge/length;mapping=np.zeros((3,size));mapping[:,1+3*i:4+3*i]=np.eye(3)
        if i:mapping[:,1+3*(i-1):4+3*(i-1)]-=np.eye(3)
        tangent=m.ea/h*(np.outer(normal,normal)+(1-h/length)*(np.eye(3)-np.outer(normal,normal)))
        matrix+=mapping.T@tangent@mapping;cross=mapping.T@(-m.ea*length/(m.cells*h*h)*normal)
        matrix[:,0]+=cross;matrix[0,:]+=cross;matrix[0,0]+=m.ea*length*length/(m.cells*m.cells*h**3)
    return matrix


def spectrum(m,length):
    q,v=w.initial(m,length=length,stretch=1.001);indices=np.array([6,*range(7,7+3*m.cells)]);mass=w.mass(m,q)[np.ix_(indices,indices)];k=stiffness(m,q);values=eigvalsh(k,mass);omega=float(np.sqrt(max(values)))
    current=.04*length/m.cells/np.sqrt(m.ea/m.density);bound=2*np.sqrt(2)/omega
    return dict(cells=m.cells,ea_n=m.ea,length_m=length,omega_max_rad_s=omega,rk4_linear_stability_bound_s=float(bound),current_mechanical_step_s=float(current),stability_ratio=float(bound/current),minimum_step_count_per_second=float(1/current),scope='Fixed-chassis taut linearization only; does not authorize larger nonlinear or electrical steps')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    rows=[spectrum(w.Model(cells=n,ea=ea,dry_mass=40.,person_mass=120.),length) for ea in (6000.,2500000.) for n in (2,8,16,32) for length in (.3,3.,16.)]
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(dict(rows=rows,parameter_status='provisional screening inputs, not measured cable stiffness'),indent=2));print(rows[-3:])
