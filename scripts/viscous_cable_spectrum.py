"""Taut Kelvin-Voigt tangent screen: physical damping can add stiffness."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy.linalg import eigvals
from scripts.cable_spectrum import stiffness
from experiments import variational_winding as w


def damping(m,q,viscosity):
    if type(viscosity) not in (int,float) or not np.isfinite(viscosity) or viscosity<0:raise ValueError('Finite nonnegative viscosity')
    q=np.asarray(q);w.validate(m,q);points=w.kinematics(m,q)[3];maps=w.kinematics(m,q)[4];h=q[6]/m.cells;matrix=np.zeros((m.size,m.size))
    for i,edge in enumerate(np.diff(points,axis=0)):
        length=np.linalg.norm(edge)
        if length<=h*(1+1e-8):raise ValueError('Strictly taut differentiable branch required')
        rate=(edge/length)@(maps[i+1]-maps[i])/h;rate[6]-=(length/h)/q[6]
        matrix+=h*viscosity*np.outer(rate,rate)
    return matrix


def spectrum(m,length,viscosity):
    q,v=w.initial(m,length=length,stretch=1.001);indices=np.array([6,*range(7,7+3*m.cells)]);mass=w.mass(m,q)[np.ix_(indices,indices)];k=stiffness(m,q);d=damping(m,q,viscosity)[np.ix_(indices,indices)];n=len(indices)
    operator=np.block([[np.zeros((n,n)),np.eye(n)],[-np.linalg.solve(mass,k),-np.linalg.solve(mass,d)]]);values=eigvals(operator)
    scale=max(abs(values));values=values[abs(values)>scale*1e-9]
    if np.max(values.real)>scale*1e-7:raise ValueError('Unexpected unstable tangent')
    def stable(dt):
        z=dt*values;return np.max(abs(1+z+z*z/2+z**3/6+z**4/24))<=1+1e-10
    lo=0.;hi=1./scale
    while stable(hi):hi*=2
    for _ in range(70):
        mid=(lo+hi)/2
        if stable(mid):lo=mid
        else:hi=mid
    step=.04*length/m.cells/np.sqrt(m.ea/m.density)
    return dict(cells=m.cells,length_m=length,viscosity_ns=viscosity,maximum_decay_rate_s=float(max(-values.real)),rk4_stability_bound_s=float(lo),mechanical_outer_step_s=float(step),outer_over_stability=float(step/lo),scope='Taut held-chassis linearization only; not nonlinear/event accuracy permission')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    rows=[spectrum(w.Model(cells=n,ea=6000.,dry_mass=40.,person_mass=120.),.3,viscosity) for viscosity in (0.,1.,6.) for n in (2,4,8,16,32)]
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(dict(rows=rows),indent=2));print(rows[-5:])
