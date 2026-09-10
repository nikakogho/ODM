"""Continuous straight-line fixture with translating carrier and distributed rope.

Engineered ideal receiver latch, not a prediction of hook attachment reliability.
The launch spring can recontact on return. All forces evaluated at shared stages.
"""
from dataclasses import dataclass,replace
import numpy as np
from . import r14_closed_material_drive as drive
from simulation.src.odm_sim.stage12a2_energy_ports import finite


@dataclass(frozen=True)
class Environment:
    initial_span: float = .1
    launch_stroke: float = .45
    launch_peak: float = 350.
    receiver_x: float = 3.
    receiver_stiffness: float = 4000.
    receiver_damping: float = 20.
    support_stiffness: float = 10000.
    support_damping: float = 500.
    receiver_aperture: float = .03

    def __post_init__(self):
        for key,value in vars(self).items():finite(value,key,positive=True)
        if self.receiver_x<=self.initial_span+self.launch_stroke:raise ValueError('Receiver overlaps launch spring')


@dataclass(frozen=True)
class State:
    drive: drive.State
    captured: bool = False
    capture_time: float | None = None
    capture_point: tuple | None = None
    missed: bool = False


def endpoints(m,y):
    n=m.mechanical.cells
    return y[8+3*(n-1):8+3*n],y[8+3*n+3*(n-1):8+6*n]


def evaluate(e,m,y,captured,capture_point=None):
    p,v=endpoints(m,y);b=y[:3];bv=y[3:6]
    compression=max(0.,e.initial_span+e.launch_stroke-(p[0]-b[0]))
    k=e.launch_peak/e.launch_stroke
    launch=np.array((k*compression,0.,0.))
    fh=launch.copy();fb=-launch-e.support_stiffness*b-e.support_damping*bv
    potential=.5*k*compression**2+.5*e.support_stiffness*(b@b)
    heat=e.support_damping*(bv@bv)
    if captured:
        displacement=p-np.array((e.receiver_x,0.,0.) if capture_point is None else capture_point)
        fh-=e.receiver_stiffness*displacement+e.receiver_damping*v
        potential+=.5*e.receiver_stiffness*(displacement@displacement)
        heat+=e.receiver_damping*(v@v)
    return fh,fb,float(heat),float(potential)


def initial(e,m):
    return State(drive.initial(m,length=e.initial_span))


def accounted(e,m,s):
    y=np.asarray(s.drive.mechanical)
    # Undo the material block's external-work subtraction: these forces belong
    # to the environment whose potentials/heat are now included in this world.
    return drive.accounted(m,s.drive)+y[-1]+s.drive.environment_heat+evaluate(e,m,y,s.captured,s.capture_point)[3]


def step(e,m,s,dt,**controls):
    def advance(state,h,captured,point=None,depth=0):
        callback=lambda time,y:evaluate(e,m,y,captured,point)[:3]
        try:return drive.step(m,state,h,environment=callback,**controls)
        except drive.ContactResolutionError:
            if depth>=20 or h<1e-9:raise
            middle=advance(state,h/2,captured,point,depth+1)
            return advance(middle,h/2,captured,point,depth+1)
    end=advance(s.drive,dt,s.captured,s.capture_point)
    if s.captured or s.missed:return replace(s,drive=end)
    p0,_=endpoints(m,np.asarray(s.drive.mechanical));p1,_=endpoints(m,np.asarray(end.mechanical))
    if p0[0]>=e.receiver_x:raise ValueError('Unlatched state beyond receiver')
    if p1[0]<e.receiver_x:return replace(s,drive=end)
    # Resolve the first plane crossing without resetting velocity, rope nodes,
    # inventory, current or mesh strain. A finite ideal aperture captures at
    # the actual hit location; this is not a funnel/keeper contact simulation.
    lo,hi=0.,dt
    for _ in range(45):
        mid=(lo+hi)/2;trial=advance(s.drive,mid,False)
        p,_=endpoints(m,np.asarray(trial.mechanical))
        if p[0]<e.receiver_x:lo=mid
        else:hi=mid
        if hi-lo<1e-12:break
    at=advance(s.drive,hi,False);p,_=endpoints(m,np.asarray(at.mechanical))
    if np.linalg.norm(p[1:])>e.receiver_aperture:return replace(s,drive=end,missed=True)
    point=(e.receiver_x,float(p[1]),float(p[2]))
    final=advance(at,dt-hi,True,point) if dt>hi else at
    return State(final,True,at.time,point)
