"""Explicit fixed Coulomb mode on rotating actual-current spatial mechanics.

Raises at capacity or slip-sign crossing. Probe mode is for an event solver's
root search only and does not authorize accepting a reversed-slip trajectory.
"""
import numpy as np
from scripts import carrier_current_join as current


class Transition(RuntimeError):
    def __init__(self,reason,indices=()):self.reason=reason;self.indices=tuple(indices);super().__init__(reason)


def select(m,y,duty,caps,*,known_zero=(),exclude=(),**switches):
    dy,_=current.evaluate(m,y,duty,caps=(0.,0.),**switches);q=np.asarray(y[:9]);v=np.asarray(y[9:18]);c=m.mechanical.carrier
    radius=current.cable.carrier.geometry(c,q[6])[0];alpha=c.diameter**2/(4*c.width*c.packing)
    incidence=np.zeros((9,2));incidence[6]=[-1/radius,1/radius];incidence[8,0]=1.
    target=-alpha/(2*radius**3)*v[6]**2*np.array([-1.,1.])
    return current.reduced_coulomb.choose(current.cable.carrier.mass(c,q),incidence,v,dy[9:18],target,np.array(caps),known_zero=known_zero,exclude=exclude)['modes']


def evaluate(m,y,duty=0.,caps=(0.,0.),*,modes,probe=False,connected=True,isolated=False,dump=False,gradient_parts=None):
    if not isinstance(modes,tuple) or len(modes)!=2 or any(type(x) is not int or x not in (-1,0,1,2) for x in modes) or type(probe) is not bool:raise ValueError('Explicit fixed modes and boolean probe')
    if len(caps)!=2 or any(type(x) not in (int,float) or not np.isfinite(x) or x<0 for x in caps) or any(mode==2 and cap!=0 for mode,cap in zip(modes,caps)):raise ValueError('Finite capacities; free ports require zero capacity')
    y=np.asarray(y);dy,row=current.evaluate(m,y,duty,connected=connected,isolated=isolated,dump=dump,gradient_parts=gradient_parts)
    q,v=y[:9],y[9:18];c=m.mechanical.carrier;radius=current.cable.carrier.geometry(c,q[6])[0];alpha=c.diameter**2/(4*c.width*c.packing)
    incidence=np.zeros((9,2));incidence[6]=[-1/radius,1/radius];incidence[8,0]=1.
    mass=current.cable.carrier.mass(c,q);response=np.linalg.solve(mass,incidence);mobility=incidence.T@response
    target=-alpha/(2*radius**3)*v[6]**2*np.array([-1.,1.]);relative=incidence.T@v
    static=np.array([1e100 if probe and mode==0 else cap for mode,cap in zip(modes,caps)])
    selected=current.reduced_coulomb.modes.fixed_mode(mobility,incidence.T@dy[9:18]-target,np.eye(2),np.ones(2),np.zeros((2,2)),static,np.array(caps),np.zeros(2),modes)
    if selected is None:raise Transition('capacity')
    tolerance=64*np.finfo(float).eps*np.sum(abs(incidence),axis=0)*max(float(max(abs(v))),1e-30)
    reversed_ports=[i for i,mode in enumerate(modes) if mode in (-1,1) and mode*relative[i]<-tolerance[i]]
    if reversed_ports and not probe:raise Transition('zero_slip',reversed_ports)
    if not probe and any(mode==0 and abs(relative[i])>1e-10 for i,mode in enumerate(modes)):raise ValueError('Static phase requires synchronized rates')
    forces=selected['forces'];dy=dy.copy();dy[9:18]+=response@forces
    heat=np.array([-f*s if mode in (-1,1) else 0. for f,s,mode in zip(forces,relative,modes)])
    if not probe and min(heat)<-1e-10:raise ValueError('Negative physical friction heat')
    dy[-2:]=heat if probe else np.maximum(heat,0.)
    return dy,dict(row,modes=modes,port_forces=forces,slip=relative,power_residual=float(row['power_residual']+forces@relative+sum(heat)),scope='Fixed rotating Coulomb phase; probe states are not accepted trajectories')
