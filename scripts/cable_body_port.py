"""Fixed-material directional cable attached to an existing articulated body.

The mount Jacobian owns force, moment and work transfer. No winding, gravity,
guides, rotor or launch is present in this deliberately isolated interface.
"""
from dataclasses import dataclass
import numpy as np
from scripts import articulated_body as body,impedance_endpoint_candidate as cable

@dataclass(frozen=True)
class Model:
    body:body.Model
    cable:cable.Model
    segment:int=0
    mount:tuple=(0.,0.,0.)

    def __post_init__(self):
        if not isinstance(self.body,body.Model) or not isinstance(self.cable,cable.Model):raise ValueError('Explicit body and cable models')
        if self.body.gravity!=(0.,0.,0.):raise ValueError('This fixed-material port screen requires zero gravity on all subsystems')
        if type(self.segment) is not int or not 0<=self.segment<len(self.body.segments) or not isinstance(self.mount,tuple) or len(self.mount)!=3 or not np.all(np.isfinite(self.mount)):raise ValueError('Valid explicit segment and local mount')
        if self.cable.masses[0]!=1.:raise ValueError('Left endpoint is a unit auxiliary port, not additional physical mass')

def initial(m,q=None,rates=None,gradient=(1.02,0.,0.)):
    count=m.body.size;q=np.zeros(count) if q is None else np.asarray(q,dtype=float);rates=np.zeros(count) if rates is None else np.asarray(rates,dtype=float);body.validate(m.body,q,rates)
    point,jac=body.point(m.body,q,m.segment,m.mount);velocity=jac@rates
    return np.r_[q,rates,point+m.cable.length*np.asarray(gradient),velocity,np.tile(gradient,m.cable.cells),np.tile(velocity,m.cable.cells)]

def evaluate(m,state):
    y=np.asarray(state,dtype=float);b=m.body.size;n=m.cable.cells
    if y.shape!=(2*b+6+6*n,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite body/cable state')
    q,rates=y[:b],y[b:2*b];body.validate(m.body,q,rates);hook=y[2*b:2*b+3];hook_v=y[2*b+3:2*b+6];g=y[2*b+6:2*b+6+3*n].reshape(n,3);v=y[2*b+6+3*n:].reshape(n,3)
    point,jac=body.point(m.body,q,m.segment,m.mount);mount_v=jac@rates
    auxiliary=np.r_[point,hook,mount_v,hook_v,g.ravel(),v.ravel()]
    change,c=cable.evaluate(m.cable,auxiliary);force=jac.T@c['endpoint_tractions'][0];r=body.evaluate(m.body,q,rates,force)
    dy=np.r_[rates,r['acceleration'],hook_v,change[9:12],change[12:]]
    h=m.cable.length/n;rho=m.cable.material.density;centers=point+h*(np.cumsum(g,axis=0)-.5*g)
    # Remove the auxiliary endpoint's unit-mass kinetic energy/momentum. The
    # actual articulated body replaces it; no endpoint mass is counted twice.
    energy=c['energy']-.5*(mount_v@mount_v)+r['energy'];momentum=c['momentum']-mount_v+r['momentum']
    angular=r['angular_momentum']+m.cable.masses[1]*np.cross(hook,hook_v)+rho*h*np.cross(centers,v).sum(axis=0)
    return dy,dict(energy=float(energy),momentum=momentum,angular_momentum=angular,closure=c['closure'],numerical_dissipation_rate=c['numerical_dissipation_rate'],body_heat_rate=r['heat_rate'],port_power_error=float(force@rates-c['endpoint_tractions'][0]@mount_v),mount_position=point,mount_velocity=mount_v,traction=c['endpoint_tractions'][0],generalized_body_force=force,scope='Fixed cable length, articulated moving mount, zero gravity; no rotating storage/material transfer, guide, motor or physical harness qualification')
