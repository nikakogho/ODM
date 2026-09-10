"""Experimental translating carrier with closed wound/free material mass.

Orientation is constrained; this is NOT articulated-body/harness integration.
The conservative ideal outlet assumption is inherited from the fixed fixture.
"""
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from . import r09_closed_reel_independent as fixed
from simulation.src.odm_sim import r10_planar_cable as cable
from simulation.src.odm_sim.r14_transfer_1d import geometry
from . import r09_transport as transport


@dataclass(frozen=True)
class Model(fixed.Model):
    dry_carrier_mass: float = 160.
    gravity: tuple = (0.,0.,0.)

    @lru_cache(maxsize=32)
    def cable(self):
        return cable.Model(dimension=3,cells=self.cells,ea=self.ea,rho=self.density,
                           viscosity=self.viscosity,gravity=self.gravity,contact_damping=0.)


def initial(m,*,position=(0.,0.,0.),velocity=(0.,0.,0.),**kwargs):
    q=fixed.initial(m,**kwargs);size=3*m.cells
    q[2:2+size]=(q[2:2+size].reshape(-1,3)+np.asarray(position)).ravel()
    q[2+size:2+2*size]=(q[2+size:2+2*size].reshape(-1,3)+np.asarray(velocity)).ravel()
    return np.concatenate((position,velocity,q))


def evaluate(m,y,drive_force=0.,hook_force=(0.,0.,0.),body_force=(0.,0.,0.)):
    n=m.cells;size=3*n;body=y[:3];velocity=y[3:6];length,u=map(float,y[6:8]);h=length/n
    p=np.vstack((body,y[8:8+size].reshape(-1,3)));g=(p[1]-p[0])/h
    v=np.vstack((velocity+u*g,y[8+size:8+2*size].reshape(-1,3)))
    # Local material-coordinate origin in this instantaneous constitutive
    # evaluation; outer paid length remains the sole inventory coordinate.
    state=cable.State(0.,length,tuple(map(tuple,p)),tuple(map(tuple,v)),impulse=(0.,0.,0.))
    gravity=np.asarray(m.gravity);fh=np.asarray(hook_force)+m.hook_mass*gravity
    row=transport.evaluate(m.cable(),state,-u,0.,((0.,0.,0.),fh),m.transport)
    acceleration=row['acceleration'].copy();position_rate=row['position_rate'];m0=m.density*h/2
    radius,j,rp=geometry(m.winding(),length);rotor_mass=j/radius**2
    carrier_mass=m.dry_carrier_mass+m.density*(m.total_length-length)
    if carrier_mass<=0:raise ValueError('Invalid carrier mass')
    force0=m0*acceleration[0]
    bias=u*((position_rate[1]-velocity)/h-g*u/(n*h))
    strain=max(0.,np.linalg.norm(g)-1.)
    material_term=.5*m.ea*strain**2+.5*m.density*u*u*(g@g-1.)
    matrix=np.zeros((4,4));matrix[:3,:3]=np.eye(3)*(carrier_mass+m0)
    matrix[:3,3]=m0*g;matrix[3,:3]=m0*g;matrix[3,3]=rotor_mass+m0*(g@g)
    rhs=np.concatenate((np.asarray(body_force)+carrier_mass*gravity+force0-m0*bias-m.density*u*u*g,
                        [drive_force+force0@g-m0*bias@g-material_term+rotor_mass*rp/radius*u*u]))
    solved=np.linalg.solve(matrix,rhs);body_acc=solved[:3];du=solved[3]
    acceleration[0]=body_acc+du*g+bias;acceleration[-1]*=m0/(m0+m.hook_mass)
    reaction=m0*acceleration[0]-force0
    energy=(row['energy']+.5*rotor_mass*u*u+.5*m.hook_mass*(v[-1]@v[-1])
            +.5*carrier_mass*(velocity@velocity)-carrier_mass*gravity@body-m.hook_mass*gravity@p[-1])
    momentum=row['momentum']+m.hook_mass*v[-1]+carrier_mass*velocity
    power=drive_force*u+np.asarray(hook_force)@v[-1]+np.asarray(body_force)@velocity
    derivative=np.concatenate((velocity,body_acc,[u,du],position_rate[1:].ravel(),acceleration[1:].ravel(),[row['loss'],power]))
    return derivative,dict(energy=energy,accounted=energy+y[-2]-y[-1],momentum=momentum,reaction=reaction,
                           total_mass=m.dry_carrier_mass+m.density*m.total_length+m.hook_mass,
                           matrix=matrix,radius=radius,radius_derivative=rp)


def step(m,y,dt,**forces):
    if dt<=0 or dt>.1*(y[6]/m.cells)/(np.sqrt(m.ea/m.density)+abs(y[7])):
        raise ValueError('Unresolved moving-carrier timestep')
    f=lambda z:evaluate(m,z,**forces)[0]
    a=f(y);b=f(y+dt*a/2);c=f(y+dt*b/2);d=f(y+dt*c)
    return y+dt*(a+2*b+2*c+d)/6
