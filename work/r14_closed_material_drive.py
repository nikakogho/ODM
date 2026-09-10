"""Experimental common-stage drive/clutch and translating material world.

No brake/capture/lifecycle yet; no articulated or free-rotation claim.
"""
from dataclasses import dataclass,replace
import numpy as np
from . import r09_moving_carrier as mechanical
from simulation.src.odm_sim import r14_electrical_transfer as electrical
from simulation.src.odm_sim.r03_friction import couple


@dataclass(frozen=True)
class Model:
    mechanical: mechanical.Model
    driver: electrical.Model


@dataclass(frozen=True)
class State:
    mechanical: tuple
    electrical: tuple
    gear_omega: float = 0.
    time: float = 0.
    clutch_heat: float = 0.
    bms_open: bool = False


def initial(m,**kwargs):
    return State(tuple(mechanical.initial(m.mechanical,**kwargs)),electrical.initial(m.driver).electrical)


def accounted(m,s):
    g=m.driver.gear;c=g.circuit;i,w,d,v,ocv=s.electrical[:5]
    return (mechanical.evaluate(m.mechanical,np.asarray(s.mechanical))[1]['accounted']+s.clutch_heat
            +.5*g.output_inertia*s.gear_omega**2+.5*c.inductance*i*i+.5*c.inertia*w*w
            +.5*g.mesh_stiffness*d*d+.5*c.bus_capacity*v*v
            +.5*c.chemical_capacity*(ocv*ocv-c.empty_voltage**2)+sum(s.electrical[5:12]))


def clutch(m,y,omega,capacity,dt):
    row=mechanical.evaluate(m.mechanical,y)[1];r=row['radius']
    response=np.linalg.solve(row['matrix'],np.array((0.,0.,0.,1.)))
    effective=float(r*r/response[3])
    result=couple(m.driver.gear.output_inertia,effective,omega,float(y[7]/r),0.,0.,capacity,capacity,dt)
    change=r*result['w2']-y[7];z=y.copy();z[7]+=change;z[3:6]+=response[:3]/response[3]*change
    return z,result['w1'],result['heat'],result['w1']==result['w2']


def step(m,s,dt,*,capacity=0.,request=0.,isolated=False,hook_force=(0.,0.,0.),body_force=(0.,0.,0.)):
    if dt<=0 or dt>m.driver.transfer.dt:raise ValueError('Joined driver timestep exceeded')
    y=np.asarray(s.mechanical);n=len(y)
    if dt>.1*(y[6]/m.mechanical.cells)/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(y[7])):
        raise ValueError('Unresolved closed material timestep')
    port,opened=electrical.electrical_port(m.driver,s.electrical,isolated=isolated,bms_open=s.bms_open)
    y,w,q1,locked=clutch(m,y,s.gear_omega,capacity,dt/2)
    z=np.concatenate((y,[w],s.electrical));jg=m.driver.gear.output_inertia
    class Unlock(Exception):pass
    def rhs(z,locked):
        y=z[:n];w=z[n];e=tuple(z[n+1:]);d,row=mechanical.evaluate(m.mechanical,y,hook_force=hook_force,body_force=body_force)
        r=row['radius'];rp=row['radius_derivative'];actual,de=port(e,w*r,r,request)
        torque=actual*r;dw=torque/jg
        if locked:
            response=np.linalg.solve(row['matrix'],np.array((0.,0.,0.,1.)))
            free_output_acc=d[7]/r-rp*y[7]**2/r**2
            transmitted=(dw-free_output_acc)/(response[3]/r**2+1/jg)
            if abs(transmitted)>capacity:raise Unlock()
            d[3:6]+=response[:3]*transmitted/r;d[7]+=response[3]*transmitted/r
            dw-=transmitted/jg
        return np.concatenate((d,[dw],de))
    def integrate(locked):
        a=rhs(z,locked);b=rhs(z+dt*a/2,locked);c=rhs(z+dt*b/2,locked);d=rhs(z+dt*c,locked)
        return z+dt*(a+2*b+2*c+d)/6
    r=mechanical.evaluate(m.mechanical,y)[1]['radius']
    try:result=integrate(capacity>0. and locked)
    except Unlock:result=integrate(False)
    y,w,q2,_=clutch(m,result[:n],float(result[n]),capacity,dt/2)
    return State(tuple(map(float,y)),tuple(map(float,result[n+1:])),float(w),s.time+dt,s.clutch_heat+q1+q2,opened)
