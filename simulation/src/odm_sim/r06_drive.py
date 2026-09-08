"""Three independently owned rotors and passive clutch/limiter/ground brake.

Symmetric operator splitting; each subflow has exact work/heat accounting.
Switching commands act at explicit step boundaries, not interpolated silently.
"""
from dataclasses import dataclass, replace
from .stage12a2_energy_ports import finite, EnergyError, rotor_step
from .r03_friction import couple


@dataclass(frozen=True)
class Drive:
    inertias: tuple = (.002,.004,.01)
    clutch_static: float = 2.
    clutch_kinetic: float = 1.5
    limiter_static: float = 1.
    limiter_kinetic: float = .8
    brake: float = 3.

    def __post_init__(self):
        if len(self.inertias)!=3: raise EnergyError('three independent inertias required')
        for i in self.inertias: finite(i,'inertia',positive=True)
        for name in ('clutch_static','clutch_kinetic','limiter_static','limiter_kinetic','brake'):
            finite(getattr(self,name),name,nonnegative=True)
        if self.clutch_kinetic>self.clutch_static or self.limiter_kinetic>self.limiter_static:
            raise EnergyError('invalid dry friction capacities')


@dataclass(frozen=True)
class State:
    omega: tuple = (0.,0.,0.)
    angle: tuple = (0.,0.,0.)
    time: float = 0.
    work: float = 0.
    clutch_heat: float = 0.
    limiter_heat: float = 0.
    brake_heat: float = 0.
    housing_impulse: float = 0.


def energy(drive,state): return sum(.5*i*w*w for i,w in zip(drive.inertias,state.omega))


def step(drive,state,torques,dt,*,clutch=True,limiter=True,brake_fraction=0.):
    finite(dt,'dt',positive=True); finite(brake_fraction,'brake command')
    if not 0<=brake_fraction<=1 or type(clutch) is not bool or type(limiter) is not bool:
        raise EnergyError('invalid switch command')
    if len(torques)!=3 or len(state.omega)!=3 or len(state.angle)!=3: raise EnergyError('three rotor coordinates required')
    for v in (*torques,*state.omega,*state.angle,state.work,state.housing_impulse): finite(v,'coordinate')
    for v in (state.time,state.clutch_heat,state.limiter_heat,state.brake_heat): finite(v,'ledger',nonnegative=True)
    if clutch and limiter and state.omega[0]==state.omega[1]==state.omega[2]:
        total=sum(drive.inertias); net=sum(torques)
        locked=rotor_step(total,state.omega[0],net,0,drive.brake*brake_fraction,dt)
        feasible=True; housing=0.
        for segment in locked['segments']:
            brake_torque=segment['brake_torque_n_m']; acceleration=(net-brake_torque)/total
            clutch_torque=torques[0]-drive.inertias[0]*acceleration
            limiter_torque=torques[0]+torques[1]-(drive.inertias[0]+drive.inertias[1])*acceleration
            feasible &= abs(clutch_torque)<=drive.clutch_static and abs(limiter_torque)<=drive.limiter_static
            housing-=brake_torque*segment['duration_s']
        if feasible:
            return replace(state,omega=(locked['omega_rad_per_s'],)*3,
                           angle=tuple(a+locked['angle_rad'] for a in state.angle),time=state.time+dt,
                           work=state.work+locked['drive_work_j'],brake_heat=state.brake_heat+locked['brake_work_j'],
                           housing_impulse=state.housing_impulse+housing)
    w=list(state.omega); angle=list(state.angle); work=0.; ch=lh=bh=impulse=0.
    def kick(h):
        nonlocal work
        for j,(torque,inertia) in enumerate(zip(torques,drive.inertias)):
            new=w[j]+torque*h/inertia
            theta=(w[j]+new)*h/2; angle[j]+=theta; work+=torque*theta; w[j]=new
    def ground(h):
        nonlocal bh,impulse
        old=w[2]
        row=rotor_step(drive.inertias[2],old,0,0,drive.brake*brake_fraction,h)
        w[2]=row['omega_rad_per_s']; bh+=row['brake_work_j']
        impulse+=drive.inertias[2]*(w[2]-old)
    def pair(j,k,static,kinetic,h):
        row=couple(drive.inertias[j],drive.inertias[k],w[j],w[k],0,0,static,kinetic,h)
        w[j],w[k]=row['w1'],row['w2']
        return row['heat']
    kick(dt/2); ground(dt/2)
    if limiter: lh+=pair(1,2,drive.limiter_static,drive.limiter_kinetic,dt/2)
    if clutch: ch+=pair(0,1,drive.clutch_static,drive.clutch_kinetic,dt)
    if limiter: lh+=pair(1,2,drive.limiter_static,drive.limiter_kinetic,dt/2)
    ground(dt/2); kick(dt/2)
    return replace(state,omega=tuple(w),angle=tuple(angle),time=state.time+dt,work=state.work+work,
                   clutch_heat=state.clutch_heat+ch,limiter_heat=state.limiter_heat+lh,
                   brake_heat=state.brake_heat+bh,housing_impulse=state.housing_impulse+impulse)
