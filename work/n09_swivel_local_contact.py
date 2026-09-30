"""Exact incident-element force for Newton probes; physical RHS unchanged.

This local assembly mirrors the current guide port for one or two elements.
Element closure against the full port is mandatory before solver adoption.
"""
import numpy as np
from numba import njit
from experiments import variational_winding as w
from scripts import n09_swivel_body as swivel,n09_rolling_guide as guide


@njit(cache=False)
def force(m,q,v,g,nodes,weights,first,last):
    result=np.zeros(m.size);R,j=w.rotation(q[3:6]);omega=j@v[3:6];axis=R@swivel.spin_axis(m,q)
    local,yaw=swivel.local_point(m,q,g.center);center_arm=R@local;center=q[:3]+center_arm;center_yaw=R@yaw;yaw_axis=R@np.asarray(m.swivel_axis)
    center_length=R@np.asarray(m.carriage_slope);outlet_arm=R@w.outlet_local(m,q[6]);outlet_length=R@w.outlet_slope(m)
    for i in range(first,last):
        start=7+3*i
        point=q[start-3:start] if i else q[:3]+outlet_arm
        velocity=v[start-3:start] if i else v[:3]+np.cross(omega,outlet_arm)+outlet_length*v[6]
        end=q[start:start+3];end_velocity=v[start:start+3];h,hp,b=w.reference_element(m,q[6],i);gradient=(end-point)/h
        for k in range(len(nodes)):
            z=(nodes[k]+1)/2;measure=weights[k]*h/2;p=(1-z)*point+z*end;delta=p-center
            depth,normal,patch=guide.surface(delta,axis,g,m.diameter/2)
            if depth<=0:continue
            beta=1-b-z*hp;elastic=g.stiffness*depth*measure*normal;value=.5*g.stiffness*depth**2*measure
            material=(1-z)*velocity+z*end_velocity+beta*v[6]*gradient
            surface=v[:3]+np.cross(omega,p-q[:3])+center_length*v[6]+v[m.guide_index]*np.cross(axis,delta)+v[m.swivel_index]*(center_yaw+np.cross(yaw_axis,delta))
            relative=material-surface;tangential=relative-normal*(normal@relative)
            sliding=-g.friction*g.stiffness*depth*measure*tangential/np.sqrt(tangential@tangential+g.speed_regularization**2);load=elastic+sliding
            result[start:start+3]+=z*load
            if i:result[start-3:start]+=(1-z)*load
            else:
                result[:3]+=(1-z)*load;result[3:6]+=j.T@np.cross(outlet_arm,(1-z)*load);result[6]+=(1-z)*(outlet_length@load)
            result[:3]-=load;result[3:6]-=j.T@np.cross(p-q[:3],load)
            result[6]+=-value*hp/h+beta*(gradient@sliding)-center_length@load
            result[m.swivel_index]-=(center_yaw+np.cross(yaw_axis,delta))@load
            result[m.guide_index]-=axis@np.cross(delta,sliding)
    return result
