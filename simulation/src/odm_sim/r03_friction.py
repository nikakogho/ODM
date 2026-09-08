"""Bounded capstan traction and exact passive two-port dry friction.

The capstan envelope is quasistatic, flexible and inextensible. It is not a
distributed elastic sliding-contact solution. All coefficients are inputs.
"""
from dataclasses import dataclass
import math
from .stage12a2_energy_ports import EnergyError, finite


@dataclass(frozen=True)
class Wrap:
    radius: float = .05
    angle: float = math.pi
    mu_static: float = .3
    mu_kinetic: float = .2

    def __post_init__(self):
        for name in ('radius', 'angle'):
            finite(getattr(self, name), name, positive=True)
        for name in ('mu_static', 'mu_kinetic'):
            finite(getattr(self, name), name, nonnegative=True)
        if self.mu_kinetic > self.mu_static or self.mu_static*self.angle > 50:
            raise EnergyError('invalid friction envelope')

    def capacity(self, tail_tension):
        tail_tension = finite(tail_tension, 'tail tension', nonnegative=True)
        return tuple(self.radius*tail_tension*math.expm1(mu*self.angle)
                     for mu in (self.mu_static, self.mu_kinetic))


def couple(i1, i2, w1, w2, torque1, torque2, static, kinetic, dt):
    """Exact constant-external-torque step with a zero-relative-speed event.

    Both angles have the same positive orientation. Friction torque is internal;
    fixed-guide reaction is recovered as the opposite torque on its support.
    Inertias/capacities are constant during this step, not silently reevaluated.
    """
    for value, name in ((i1,'inertia1'),(i2,'inertia2'),(dt,'dt')):
        finite(value, name, positive=True)
    for value, name in ((w1,'w1'),(w2,'w2'),(torque1,'torque1'),(torque2,'torque2')):
        finite(value, name)
    for value in (static, kinetic): finite(value, 'capacity', nonnegative=True)
    if kinetic > static: raise EnergyError('kinetic exceeds static capacity')
    old1,old2=w1,w2
    inv=1/i1+1/i2; drive=torque1/i1-torque2/i2
    remaining=dt; angle1=angle2=heat=impulse=0.; segments=[]
    for _ in range(3):
        if remaining <= 0: break
        relative=w1-w2
        if relative == 0 and abs(drive/inv) <= static:
            friction=drive/inv; mode='STICK'; stop=math.inf
        else:
            direction=math.copysign(1.,relative if relative else drive)
            friction=direction*kinetic; mode='SLIP'
            accel=drive-friction*inv
            stop=-relative/accel if relative*accel < 0 else math.inf
        h=min(remaining,stop)
        a1=(torque1-friction)/i1; a2=(torque2+friction)/i2
        x1=w1*h+.5*a1*h*h; x2=w2*h+.5*a2*h*h
        q=friction*(x1-x2) if mode=='SLIP' else 0.
        if q < -1e-12: raise EnergyError('active friction')
        angle1+=x1; angle2+=x2; heat+=max(0.,q); impulse+=friction*h
        w1+=a1*h; w2+=a2*h
        if stop <= remaining or mode=='STICK':
            common=(i1*w1+i2*w2)/(i1+i2); w1=w2=common
        segments.append({'duration':h,'mode':mode,'friction':friction,'heat':max(0.,q)})
        remaining-=h
    if remaining > 1e-12*dt: raise EnergyError('unresolved event')
    work=torque1*angle1+torque2*angle2
    dk=.5*i1*(w1*w1-old1*old1)+.5*i2*(w2*w2-old2*old2)
    return {'w1':w1,'w2':w2,'angle1':angle1,'angle2':angle2,'heat':heat,
            'work':work,'energy_residual':dk+heat-work,
            'momentum_residual':i1*(w1-old1)+i2*(w2-old2)-(torque1+torque2)*dt,
            'friction_impulse':impulse,'segments':segments}


def adiabatic_heat(heat, fraction, capacity1, capacity2, temperature1, temperature2):
    """Explicit selected heat partition, no cooling or invented numerical heat."""
    finite(heat,'heat',nonnegative=True); finite(fraction,'fraction')
    if not 0 <= fraction <= 1: raise EnergyError('heat fraction outside [0,1]')
    for c in (capacity1,capacity2): finite(c,'heat capacity',positive=True)
    for t in (temperature1,temperature2): finite(t,'temperature')
    return (temperature1+heat*fraction/capacity1,
            temperature2+heat*(1-fraction)/capacity2)
