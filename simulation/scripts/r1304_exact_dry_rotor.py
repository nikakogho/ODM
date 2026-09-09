"""Independent closed-form constant-torque dry-rotor reference.

No cable solver, numerical projection, Jacobian or time integrator is imported.
The cable is fixed and supplies a constant resisting torque capacity.
"""
import math


def advance(angle,omega,duration,torque,inertia,capacity):
    values=(angle,omega,duration,torque,inertia,capacity)
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in values):
        raise ValueError('Finite scalar reference inputs required')
    if duration<0 or inertia<=0 or capacity<0: raise ValueError('Invalid time, inertia or friction capacity')
    left=duration; heat=0.; work=0.; stops=[]
    for _ in range(3):
        if left==0: break
        if omega==0 and abs(torque)<=capacity: break
        sign=math.copysign(1.,omega if omega!=0 else torque)
        acceleration=(torque-sign*capacity)/inertia
        stopping=-omega/acceleration if omega*acceleration<0 else math.inf
        h=min(left,stopping); displacement=omega*h+.5*acceleration*h*h
        angle+=displacement; heat+=capacity*abs(displacement); work+=torque*displacement
        omega+=acceleration*h; left-=h
        if stopping<=h:
            omega=0.; stops.append(duration-left)
    else: raise RuntimeError('Unexpected reference event count')
    return dict(angle=angle,omega=omega,heat_J=heat,work_J=work,stop_times_s=stops)
