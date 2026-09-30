"""Local compiled assembly of the declared spinning-guide contact/work port."""
from collections import namedtuple
from functools import lru_cache
import numpy as np
from numba import njit
from numba.extending import register_jitable
from experiments import variational_compiled as compiled,variational_winding as w
from scripts import n09_rolling_guide as reference
from scripts import n09_swivel_body as swivel
from scripts.variational_dissipation import quadrature_rule

Parameters=namedtuple('GuideParameters',reference.Guide.__dataclass_fields__)
register_jitable(reference.profile.closest)
register_jitable(reference.surface)


@lru_cache(maxsize=128)
def parameters(g):return Parameters(*(tuple(map(float,g.center)) if k=='center' else float(getattr(g,k)) for k in Parameters._fields))


@njit(cache=False)
def kernel(m,q,v,g,nodes,weights):
    force=np.zeros(m.size);heat=energy=0.;reaction=np.zeros(3);moment=np.zeros(3);peak=0.;contact_torque=0.;samples=0
    r,j=w.rotation(q[3:6]);omega=j@v[3:6];axis=r@swivel.spin_axis(m,q)
    center_arm=r@(np.asarray(g.center)+np.asarray(m.carriage_slope)*(q[6]-m.carriage_reference_length));center=q[:3]+center_arm;center_length=r@np.asarray(m.carriage_slope)
    center_yaw=np.zeros(3);yaw_axis=np.zeros(3)
    if m.swivel_mass:
        local,yaw=swivel.local_point(m,q,g.center);center_arm=r@local;center=q[:3]+center_arm;center_yaw=r@yaw;yaw_axis=r@np.asarray(m.swivel_axis)
    outlet_arm=r@w.outlet_local(m,q[6]);outlet_length=r@w.outlet_slope(m);point=q[:3]+outlet_arm;velocity=v[:3]+np.cross(omega,outlet_arm)+outlet_length*v[6]
    for i in range(m.cells):
        start=7+3*i;end=q[start:start+3];end_velocity=v[start:start+3];h,hp,b=w.reference_element(m,q[6],i);gradient=(end-point)/h
        for k in range(len(nodes)):
            z=(nodes[k]+1)/2;measure=weights[k]*h/2;p=(1-z)*point+z*end;delta=p-center
            depth,normal,patch=reference.surface(delta,axis,g,m.diameter/2)
            if depth<=0:continue
            samples+=1;peak=max(peak,depth);beta=1-b-z*hp
            elastic=g.stiffness*depth*measure*normal;value=.5*g.stiffness*depth**2*measure;energy+=value
            material=(1-z)*velocity+z*end_velocity+beta*v[6]*gradient
            surface=v[:3]+np.cross(omega,p-q[:3])+center_length*v[6]+v[m.guide_index]*np.cross(axis,delta)
            if m.swivel_mass:surface+=v[m.swivel_index]*(center_yaw+np.cross(yaw_axis,delta))
            relative=material-surface;tangential=relative-normal*(normal@relative)
            sliding=-g.friction*g.stiffness*depth*measure*tangential/np.sqrt(tangential@tangential+g.speed_regularization**2)
            load=elastic+sliding
            force[start:start+3]+=z*load
            if i>0:force[start-3:start]+=(1-z)*load
            else:
                force[:3]+=(1-z)*load;force[3:6]+=j.T@np.cross(outlet_arm,(1-z)*load)
                force[6]+=(1-z)*(outlet_length@load)
            force[:3]-=load;force[3:6]-=j.T@np.cross(p-q[:3],load)
            force[6]+=-value*hp/h+beta*(gradient@sliding)-center_length@load
            if m.swivel_mass:force[m.swivel_index]-=(center_yaw+np.cross(yaw_axis,delta))@load
            torque=-axis@np.cross(delta,sliding);force[m.guide_index]+=torque;contact_torque+=torque
            heat-=sliding@relative;reaction-=load;moment-=np.cross(delta,load)
        point=end;velocity=end_velocity
    speed=v[m.guide_index];bearing=g.bearing_viscous*speed+g.bearing_coulomb*np.tanh(speed/g.bearing_speed_regularization)
    force[m.guide_index]-=bearing;bearing_heat=bearing*speed;heat+=bearing_heat
    yaw_bearing=yaw_heat=0.
    if m.swivel_mass:
        speed=v[m.swivel_index];yaw_bearing=g.swivel_viscous*speed+g.swivel_coulomb*np.tanh(speed/g.swivel_speed_regularization)
        force[m.swivel_index]-=yaw_bearing;yaw_heat=yaw_bearing*speed;heat+=yaw_heat
    return force,heat,energy,reaction,moment,peak,contact_torque,bearing,bearing_heat,samples,yaw_bearing,yaw_heat


def evaluate(m,q,v,g,order):
    nodes,weights=quadrature_rule(order)
    f,H,U,reaction,moment,peak,torque,bearing,bearing_heat,samples,yaw_bearing,yaw_heat=kernel(compiled.parameters(m),np.asarray(q,dtype=float),np.asarray(v,dtype=float),parameters(g),nodes,weights)
    return f,float(H),float(U),dict(owner_reaction_N=reaction,owner_moment_Nm=moment,
        contact_spin_torque_Nm=float(torque),bearing_torque_Nm=float(bearing),bearing_heat_W=float(bearing_heat),penetration_m=float(peak),active_samples=int(samples),
        swivel_bearing_torque_Nm=float(yaw_bearing),swivel_bearing_heat_W=float(yaw_heat))
