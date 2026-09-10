"""Distributed quadratic air drag with explicit fluid loss and wind work.

Coefficients are provisional constant inputs, not a Reynolds-qualified rope law.
"""
from dataclasses import dataclass
import numpy as np
from numba import njit
from simulation.src.odm_sim.stage12a2_energy_ports import finite


@dataclass(frozen=True)
class Air:
    density: float = 1.225
    normal_coefficient: float = 1.2
    axial_coefficient: float = .01
    wind: tuple = (0.,0.,0.)

    def __post_init__(self):
        for value in (self.density,self.normal_coefficient,self.axial_coefficient):finite(value,'air parameter',nonnegative=True)
        if len(self.wind)!=3:raise ValueError('Spatial wind required')
        for value in self.wind:finite(value,'wind component')


@njit(cache=True)
def forces_raw(density,normal_coefficient,axial_coefficient,wind,p,v,diameter):
    # Four-point Gauss integration of linearly interpolated velocity. A single
    # midpoint has a spurious zero-drag alternating-node mode.
    points=(.06943184420297371,.33000947820757187,.6699905217924281,.9305681557970262)
    weights=(.17392742256872693,.32607257743127307,.32607257743127307,.17392742256872693)
    nodal=np.zeros_like(p);heat=0.;work=0.
    for i in range(len(p)-1):
        edge=p[i+1]-p[i];length=np.sqrt(np.dot(edge,edge));tangent=edge/length
        for z,weight in zip(points,weights):
            relative=(1-z)*v[i]+z*v[i+1]-wind
            axial=np.dot(relative,tangent)*tangent;normal=relative-axial
            f=-.5*density*diameter*length*weight*(normal_coefficient*np.sqrt(np.dot(normal,normal))*normal
                 +np.pi*axial_coefficient*np.sqrt(np.dot(axial,axial))*axial)
            nodal[i]+=(1-z)*f;nodal[i+1]+=z*f
            heat-=np.dot(f,relative);work+=np.dot(f,wind)
    return nodal,heat,work


def forces(a,p,v,diameter):
    p=np.asarray(p,dtype=float);v=np.asarray(v,dtype=float);finite(diameter,'rope diameter',positive=True)
    if p.ndim!=2 or p.shape[1]!=3 or p.shape!=v.shape or len(p)<2 or not np.all(np.isfinite(p)) or not np.all(np.isfinite(v)):
        raise ValueError('Finite spatial cable states required')
    edges=np.diff(p,axis=0);lengths=np.linalg.norm(edges,axis=1)
    if np.min(lengths)<=1e-12:raise ValueError('Collapsed aerodynamic element')
    return forces_raw(a.density,a.normal_coefficient,a.axial_coefficient,np.asarray(a.wind),p,v,diameter)


def augment(m,a,y,d,row):
    n=m.cells;h=y[6]/n;g=(y[8:11]-y[:3])/h
    p=np.vstack((y[:3],y[8:8+3*n].reshape(n,3)))
    v=np.vstack((y[3:6]+y[7]*g,y[8+3*n:8+6*n].reshape(n,3)))
    force,heat,work=forces(a,p,v,m.diameter)
    rhs=np.concatenate((force[0],[force[0]@g]));m0=m.density*h/2;body=m.dry_carrier_mass+m.density*(m.total_length-y[6])
    if 'matrix' in row:response=np.linalg.solve(row['matrix'],rhs)
    else:
        du=row['response'][3]*(rhs[3]-m0*(g@force[0])/(body+m0))
        response=np.concatenate(((force[0]-m0*g*du)/(body+m0),[du]))
    d[3:6]+=response[:3];d[7]+=response[3]
    masses=np.full(n,m.density*h);masses[-1]=m0+m.hook_mass
    d[8+3*n:8+6*n]+=(force[1:]/masses[:,None]).ravel()
    row.update(air_heat_rate=heat,air_work_rate=work,air_force=force.sum(axis=0))
    return d,row


def step_limit(m,a,y):
    n=m.cells;h=y[6]/n;p=np.vstack((y[:3],y[8:8+3*n].reshape(n,3)));g=np.diff(p,axis=0)/h
    v=np.vstack((y[3:6]+y[7]*g[0],y[8+3*n:8+6*n].reshape(n,3)))-np.asarray(a.wind)
    rate=a.density*m.diameter*(a.normal_coefficient+np.pi*a.axial_coefficient)*float(np.max(np.linalg.norm(v,axis=1)))*float(np.max(np.linalg.norm(g,axis=1)))/m.density
    return .05/(rate+1e-30)
