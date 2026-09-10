"""Unpromoted fixed-outlet ALE/material-interface experiment.

Kept outside regression sources while the preceding source-frozen checkpoint
runs. This is an experiment, not an integrated-world implementation.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from simulation.src.odm_sim import r10_planar_cable as cable
from simulation.src.odm_sim import r14_transfer_1d as reel
from . import r09_transport as transport


@dataclass(frozen=True)
class Model:
    cells: int = 4
    ea: float = 100.
    density: float = .015
    hook_mass: float = .45
    hardware_inertia: float = .0006
    total_length: float = 25.
    core_radius: float = .03
    width: float = .08
    diameter: float = .005
    packing: float = .8
    viscosity: float = 0.
    transport: str = 'upwind'

    @lru_cache(maxsize=32)
    def cable(self):return cable.Model(dimension=3,cells=self.cells,ea=self.ea,rho=self.density,
                                      viscosity=self.viscosity,gravity=(0.,0.,0.),contact_damping=0.)
    @lru_cache(maxsize=32)
    def winding(self):return reel.Parameters(output_inertia=self.hardware_inertia,available_length=self.total_length,
                                             radius=self.core_radius,winding_width=self.width,winding_diameter=self.diameter,
                                             winding_packing=self.packing,winding_density=self.density)


def initial(m,length=1.,stretch=1.,speed=0.):
    p=np.zeros((m.cells+1,3));p[:,0]=np.linspace(0,length*stretch,m.cells+1)
    v=np.zeros_like(p);v[:,0]=speed*stretch
    return np.concatenate(([length,speed],p.ravel(),v.ravel(),[0.,0.]))


def evaluate(m,y,drive_force=0.,hook_force=(0.,0.,0.)):
    n=m.cells;size=3*(n+1);length,u=map(float,y[:2])
    p=y[2:2+size].reshape(-1,3);v=y[2+size:2+2*size].reshape(-1,3)
    h=length/n;g=(p[1]-p[0])/h
    if np.linalg.norm(p[0])>1e-9 or np.linalg.norm(v[0]-u*g)>1e-7:
        raise ValueError('outlet kinematic constraint not satisfied')
    # Instantaneous homogeneous-span evaluator: use a local material origin.
    # The outer state owns global inventory; subtracting total-(total-length)
    # here would give its mass/gradient a different rounded length.
    state=cable.State(0.,length,tuple(map(tuple,p)),tuple(map(tuple,v)),impulse=(0.,0.,0.))
    row=transport.evaluate(m.cable(),state,-u,0.,((0.,0.,0.),hook_force),m.transport)
    acceleration=row['acceleration'].copy();position_rate=row['position_rate'].copy()
    r,j,rp=reel.geometry(m.winding(),length);mass=j/r**2;m0=m.density*h/2
    force0=m0*acceleration[0]
    # Different upwind donors are used on payout and retrieval. Differentiate
    # the actual first node position and changing cell width, not a payout-only
    # simplification of that derivative.
    bias=u*(position_rate[1]/h-g*u/(n*h))
    strain=max(0.,np.linalg.norm(g)-1.)
    # Reynolds energy transport at the free cut minus stored material export.
    material_term=.5*m.ea*strain**2+.5*m.density*u*u*(g@g-1.)
    du=(drive_force+force0@g-m0*bias@g-material_term+mass*rp/r*u*u)/(mass+m0*(g@g))
    acceleration[0]=du*g+bias;position_rate[0]=0.
    acceleration[-1]*=m0/(m0+m.hook_mass)
    reaction=m0*acceleration[0]-force0
    power=drive_force*u+np.asarray(hook_force)@v[-1]
    energy=row['energy']+.5*mass*u*u+.5*m.hook_mass*(v[-1]@v[-1])
    dy=np.concatenate(([u,du],position_rate.ravel(),acceleration.ravel(),[row['loss'],power]))
    return dy,dict(energy=energy,accounted=energy+y[-2]-y[-1],reaction=reaction,
                   total_mass=m.density*m.total_length+m.hook_mass,material_term=material_term)


def step(m,y,dt,drive_force=0.,hook_force=(0.,0.,0.)):
    # Constraints are not projected; stage residuals diagnose this experiment.
    f=lambda z:evaluate(m,z,drive_force,hook_force)[0]
    a=f(y);b=f(y+dt*a/2);c=f(y+dt*b/2);d=f(y+dt*c)
    return y+dt*(a+2*b+2*c+d)/6
