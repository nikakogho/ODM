"""Independent-coordinate version of the unpromoted ALE interface experiment.

Outlet position and material velocity are algebraically reconstructed, not
separate states projected after a step. Hook force may depend on stage state.
"""
import numpy as np
from . import r09_closed_reel_prototype as reference
Model=reference.Model


def reduce(m,y):
    size=3*(m.cells+1)
    return np.concatenate((y[:2],y[5:2+size],y[5+size:2+2*size],y[-2:]))


def expand(m,y):
    size=3*m.cells;length,u=y[:2]
    p=np.concatenate((np.zeros(3),y[2:2+size]));g=p[3:6]/(length/m.cells)
    v=np.concatenate((u*g,y[2+size:2+2*size]))
    return np.concatenate((y[:2],p,v,y[-2:]))


def initial(m,**kwargs):return reduce(m,reference.initial(m,**kwargs))


def evaluate(m,y,drive_force=0.,hook_force=(0.,0.,0.)):
    f=hook_force(m,y) if callable(hook_force) else hook_force
    d,row=reference.evaluate(m,expand(m,y),drive_force,f)
    return reduce(m,d),row


def step(m,y,dt,drive_force=0.,hook_force=(0.,0.,0.)):
    if dt<=0 or dt>.1*(y[0]/m.cells)/(np.sqrt(m.ea/m.density)+abs(y[1])):
        raise ValueError('Unresolved experiment timescale')
    f=lambda z:evaluate(m,z,drive_force,hook_force)[0]
    a=f(y);b=f(y+dt*a/2);c=f(y+dt*b/2);d=f(y+dt*c)
    return y+dt*(a+2*b+2*c+d)/6
