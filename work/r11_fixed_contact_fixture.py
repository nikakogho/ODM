"""Fixed material only: dynamic self-contact energy/momentum benchmark."""
from dataclasses import dataclass
import numpy as np
from . import r11_self_contact as contact
from simulation.src.odm_sim import r10_planar_cable as cable


@dataclass(frozen=True)
class Model(cable.Model):
    dimension: int = 3
    gravity: tuple = (0.,0.,0.)
    viscosity: float = 0.
    self_contact: contact.Model = contact.Model(stiffness=1000.,damping=1.,order=4)

    def additional_terms(self,state):
        h=(state.b-state.a)/self.cells
        r=contact.cable(self.self_contact,state.positions,state.velocities,h)
        return dict(force=r['force'],external_force=np.zeros_like(r['force']),energy=r['energy'],loss=r['loss'])


def initial(n=8):
    x=np.linspace(0.,1.,n+1)
    p=np.vstack((np.column_stack((x,x*0,x*0)),np.column_stack((x[::-1],x*0+.004,x*0))))
    v=np.zeros_like(p);v[:n+1,1]=.02;v[n+1:,1]=-.02
    return cable.State(0.,(2*n+1)/n,tuple(map(tuple,p)),tuple(map(tuple,v)),impulse=(0.,0.,0.))


def evaluate(m,s):return cable.evaluate(m,s,end_forces=((0.,0.,0.),(0.,0.,0.)))


def step(m,s,dt):
    # Explicitly no payout/cut ports: this fixture cannot be used to claim
    # that contact transport has been implemented.
    n=m.cells+1;p=np.asarray(s.positions);v=np.asarray(s.velocities)
    z=np.concatenate((p.ravel(),v.ravel(),[s.heat]))
    def rhs(z):
        state=cable.State(s.a,s.b,tuple(map(tuple,z[:3*n].reshape(n,3))),tuple(map(tuple,z[3*n:6*n].reshape(n,3))),impulse=(0.,0.,0.))
        r=evaluate(m,state)
        return np.concatenate((r['position_rate'].ravel(),r['acceleration'].ravel(),[r['loss']]))
    a=rhs(z);b=rhs(z+dt*a/2);c=rhs(z+dt*b/2);d=rhs(z+dt*c)
    result=z+dt*(a+2*b+2*c+d)/6
    return cable.State(s.a,s.b,tuple(map(tuple,result[:3*n].reshape(n,3))),tuple(map(tuple,result[3*n:6*n].reshape(n,3))),
                       time=s.time+dt,heat=float(result[-1]),impulse=(0.,0.,0.))
