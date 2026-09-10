"""Experimental common-stage drive/clutch/brake and translating material world.

No capture/lifecycle yet; no articulated or free-rotation claim.
"""
from dataclasses import dataclass,replace
from functools import lru_cache
import numpy as np
from . import r09_moving_carrier as mechanical
from . import r09_compiled as compiled
from . import r11_material_contact as contact_join
from . import r11_hard_contact as hard_contact
from simulation.src.odm_sim import r14_electrical_transfer as electrical
from simulation.src.odm_sim.r03_friction import couple
from simulation.src.odm_sim.stage12a2_energy_ports import rotor_step,finite


@dataclass(frozen=True)
class Model:
    mechanical: mechanical.Model
    driver: electrical.Model
    numerical_backend: str = 'reference'
    self_contact: contact_join.contact.Model | None = None
    hard_contact: bool = False

    def __post_init__(self):
        if self.numerical_backend not in ('reference','compiled'):raise ValueError('Unknown material backend')
        if not isinstance(self.mechanical,mechanical.Model) or not isinstance(self.driver,electrical.Model):
            raise ValueError('Explicit material and driver models required')
        self.mechanical.cable();self.mechanical.winding()
        finite(self.mechanical.dry_carrier_mass,'dry carrier mass',positive=True)
        finite(self.mechanical.hook_mass,'hook mass',positive=True)
        if self.mechanical.transport not in ('upwind','centered','energy_centered'):raise ValueError('Unknown transport scheme')
        if self.self_contact is not None and not isinstance(self.self_contact,contact_join.contact.Model):raise ValueError('Explicit self-contact model required')
        if self.self_contact is not None and self.self_contact.diameter!=self.mechanical.diameter:raise ValueError('Contact and wound rope must share one diameter')
        if type(self.hard_contact) is not bool or (self.hard_contact and self.self_contact is not None):raise ValueError('Select one explicit contact model')
        if self.hard_contact and self.mechanical.transport=='upwind':raise ValueError('Hard contact requires a velocity-independent mesh map')


@dataclass(frozen=True)
class State:
    mechanical: tuple
    electrical: tuple
    gear_omega: float = 0.
    time: float = 0.
    clutch_heat: float = 0.
    bms_open: bool = False
    brake_heat: float = 0.
    brake_housing_impulse: float = 0.
    environment_heat: float = 0.
    collision_heat: float = 0.


@lru_cache(maxsize=32)
def _parameters(m):
    result=compiled.parameters(m);result.setflags(write=False);return result


def material(m,y,*,hook_force=(0.,0.,0.),body_force=(0.,0.,0.)):
    if m.numerical_backend=='reference':
        d,row=mechanical.evaluate(m.mechanical,y,hook_force=hook_force,body_force=body_force)
        row['response']=np.linalg.solve(row['matrix'],np.array((0.,0.,0.,1.)))
        if m.self_contact is not None:d,row=contact_join.augment(m.mechanical,m.self_contact,y,d,row)
        return d,row
    d,e,p,peak,response,r,rp=compiled.evaluate_raw(_parameters(m.mechanical),y,np.asarray(hook_force,dtype=float),np.asarray(body_force,dtype=float),0.,True)
    row=dict(accounted=e,momentum=p,peak_tension=peak,response=response,radius=r,radius_derivative=rp)
    if m.self_contact is not None:d,row=contact_join.augment(m.mechanical,m.self_contact,y,d,row,compiled=True)
    return d,row


def initial(m,**kwargs):
    result=State(tuple(map(float,mechanical.initial(m.mechanical,**kwargs))),electrical.initial(m.driver).electrical)
    validate(m,result);return result


def validate(m,s):
    if not isinstance(s,State) or not isinstance(s.mechanical,tuple) or len(s.mechanical)!=6*m.mechanical.cells+10:
        raise ValueError('Complete material state required')
    if not isinstance(s.electrical,tuple) or len(s.electrical)!=13 or type(s.bms_open) is not bool:
        raise ValueError('Complete electrical state and boolean latch required')
    for value in (*s.mechanical,*s.electrical,s.gear_omega,s.brake_housing_impulse):finite(value,'joined state')
    for value in (s.time,s.clutch_heat,s.brake_heat,s.environment_heat,s.collision_heat,s.mechanical[-2],*s.electrical[5:12]):finite(value,'time or heat',nonnegative=True)
    if not 0<s.mechanical[6]<m.mechanical.total_length:raise ValueError('Material inventory outside domain')


def accounted(m,s):
    g=m.driver.gear;c=g.circuit;i,w,d,v,ocv=s.electrical[:5]
    return (material(m,np.asarray(s.mechanical))[1]['accounted']+s.clutch_heat+s.brake_heat+s.collision_heat
            +.5*g.output_inertia*s.gear_omega**2+.5*c.inductance*i*i+.5*c.inertia*w*w
            +.5*g.mesh_stiffness*d*d+.5*c.bus_capacity*v*v
            +.5*c.chemical_capacity*(ocv*ocv-c.empty_voltage**2)+sum(s.electrical[5:12]))


def clutch(m,y,omega,capacity,dt):
    row=material(m,y)[1];r=row['radius'];response=row['response']
    effective=float(r*r/response[3])
    result=couple(m.driver.gear.output_inertia,effective,omega,float(y[7]/r),0.,0.,capacity,capacity,dt)
    change=r*result['w2']-y[7];z=y.copy();z[7]+=change;z[3:6]+=response[:3]/response[3]*change
    linked=result['w1']==result['w2']
    # A sticking subflow has one velocity coordinate. Canonicalize its stored
    # angular representation, avoiding a multiply/divide round-trip mode error.
    w=float(z[7]/r) if linked else result['w1']
    return z,w,result['heat'],linked


def ground(m,y,omega,capacity,brake,dt,linked=None):
    if brake==0.:return y,omega,0.,0.
    row=material(m,y)[1];r=row['radius'];response=row['response']
    effective=float(r*r/response[3]);jg=m.driver.gear.output_inertia;out=float(y[7]/r)
    locked=(omega==out if linked is None else linked) and capacity>0. and brake*jg/(effective+jg)<=capacity
    inertia=effective+jg if locked else effective
    result=rotor_step(inertia,out,0.,0.,brake,dt)
    change=r*result['omega_rad_per_s']-y[7];z=y.copy();z[7]+=change;z[3:6]+=response[:3]/response[3]*change
    w=float(z[7]/r) if locked else omega
    # Housing receives the opposite angular impulse of the grounded rotors.
    impulse=-inertia*(result['omega_rad_per_s']-out)
    return z,w,result['brake_work_j'],impulse


def step(m,s,dt,*,capacity=0.,brake=0.,request=0.,isolated=False,hook_force=(0.,0.,0.),body_force=(0.,0.,0.),environment=None):
    validate(m,s);finite(dt,'step',positive=True);finite(request,'force request')
    for force in (hook_force,body_force):
        if len(force)!=3:raise ValueError('Spatial force required')
        for value in force:finite(value,'spatial force')
    if dt<=0 or dt>m.driver.transfer.dt:raise ValueError('Joined driver timestep exceeded')
    finite(brake,'output brake capacity',nonnegative=True);finite(capacity,'clutch capacity',nonnegative=True)
    y=np.asarray(s.mechanical);n=len(y)
    if dt>.1*(y[6]/m.mechanical.cells)/(np.sqrt(m.mechanical.ea/m.mechanical.density)+abs(y[7])):
        raise ValueError('Unresolved closed material timestep')
    if dt>viscosity_step_limit(m,y):raise ValueError('Unresolved material viscosity timestep')
    if m.self_contact is not None and dt>min(.1*np.sqrt(m.mechanical.density/m.self_contact.stiffness),.1*m.mechanical.density/(m.self_contact.damping+1e-30)):
        raise ValueError('Unresolved contact timestep')
    if m.self_contact is not None and dt>contact_step_limit(m,y):raise ValueError('Unresolved contact travel timestep')
    port,opened=electrical.electrical_port(m.driver,s.electrical,isolated=isolated,bms_open=s.bms_open)
    collision_heat=0.
    if m.hard_contact:y,collision_heat,_=hard_contact.project(m.mechanical,y,m.mechanical.diameter,dt)
    y,w,bq1,bi1=ground(m,y,s.gear_omega,capacity,brake,dt/2)
    y,w,q1,locked=clutch(m,y,w,capacity,dt/2)
    z=np.concatenate((y,[w],s.electrical,[s.brake_housing_impulse,s.environment_heat]));jg=m.driver.gear.output_inertia
    class Unlock(Exception):pass
    def rhs(z,locked,time):
        y=z[:n];w=z[n];e=tuple(z[n+1:n+14]);loss=0.
        fh,fb=hook_force,body_force
        if environment is not None:
            fh,fb,loss=environment(time,y.copy())
            if len(fh)!=3 or len(fb)!=3:raise ValueError('Environment spatial forces required')
            for value in (*fh,*fb):finite(float(value),'environment force')
            finite(float(loss),'environment loss',nonnegative=True)
        d,row=material(m,y,hook_force=fh,body_force=fb)
        r=row['radius'];rp=row['radius_derivative'];actual,de=port(e,w*r,r,request)
        torque=actual*r;dw=torque/jg;response=row['response'];brake_torque=0.;transmitted=0.
        required=-d[7]*r/response[3]
        static=False
        if brake>0. and y[7]==0.:
            if locked and w==0. and abs(torque)<=capacity and abs(required-torque)<=brake:
                transmitted=torque;brake_torque=required-torque;static=True;dw=0.
            elif not locked and abs(required)<=brake:
                brake_torque=required;static=True
        if static:
            d[3:6]+=response[:3]*required/r;d[7]=0.
        elif locked:
            free_output_acc=d[7]/r-rp*y[7]**2/r**2
            transmitted=(dw-free_output_acc)/(response[3]/r**2+1/jg)
            if abs(transmitted)>capacity:raise Unlock()
            d[3:6]+=response[:3]*transmitted/r;d[7]+=response[3]*transmitted/r
            dw-=transmitted/jg
        return np.concatenate((d,[dw],de,[-brake_torque,loss]))
    def integrate(locked):
        a=rhs(z,locked,s.time);b=rhs(z+dt*a/2,locked,s.time+dt/2);c=rhs(z+dt*b/2,locked,s.time+dt/2);d=rhs(z+dt*c,locked,s.time+dt)
        return z+dt*(a+2*b+2*c+d)/6
    r=material(m,y)[1]['radius']
    try:result=integrate(capacity>0. and locked)
    except Unlock:result=integrate(False)
    y,w,q2,linked=clutch(m,result[:n],float(result[n]),capacity,dt/2)
    y,w,bq2,bi2=ground(m,y,w,capacity,brake,dt/2,linked)
    final=State(tuple(map(float,y)),tuple(map(float,result[n+1:n+14])),float(w),s.time+dt,s.clutch_heat+q1+q2,opened,
                s.brake_heat+bq1+bq2,float(result[-2])+bi1+bi2,float(result[-1]),s.collision_heat+collision_heat)
    validate(m,final)
    if m.self_contact is not None:
        p=np.vstack((y[:3],y[8:8+3*m.mechanical.cells].reshape(m.mechanical.cells,3)))
        if contact_join.contact.minimum_distance_raw(p,y[6]/m.mechanical.cells,m.self_contact.diameter)<.5*m.self_contact.diameter:
            raise ValueError('Contact compression exceeds provisional half-diameter domain')
    if m.hard_contact and hard_contact.minimum_distance(m.mechanical,np.asarray(final.mechanical),m.mechanical.diameter)<m.mechanical.diameter-1e-9:
        raise ContactResolutionError('Post-step contact gap requires refinement')
    return final


class ContactResolutionError(ValueError):pass


def contact_step_limit(m,y):
    if m.self_contact is None:return float('inf')
    n=m.mechanical.cells;g=(y[8:11]-y[:3])/(y[6]/n)
    v=np.vstack((y[3:6],y[3:6]+y[7]*g,y[8+3*n:8+6*n].reshape(n,3)))
    maximum=float(np.max(np.linalg.norm(v,axis=1)))
    return .1*m.self_contact.diameter/(2*maximum+1e-30)


def viscosity_step_limit(m,y):
    return .1*m.mechanical.density*(y[6]/m.mechanical.cells)**2/(m.mechanical.viscosity+1e-30)
