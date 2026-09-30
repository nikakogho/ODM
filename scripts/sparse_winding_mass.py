"""Local sparse assembly of the unchanged variational kinetic-energy matrix."""
import numpy as np
from numba.extending import register_jitable
from experiments import variational_winding as w
from scripts import n09_single_layer_storage as single_storage,n09_phased_carriage as carriage
from scripts import n09_swivel_body as swivel


@register_jitable
def add(result,indices,mapping,metric):
    block=mapping.T@metric@mapping
    for i in range(len(indices)):
        for j in range(len(indices)):result[indices[i],indices[j]]+=block[i,j]


@register_jitable
def mass(m,q):
    q=np.asarray(q)*1.;size=m.size;result=np.zeros((size,size),dtype=q.dtype);identity=np.eye(3,dtype=q.dtype);r,j=w.rotation(q[3:6]);axis=r@np.asarray(m.axis,dtype=q.dtype)
    stored=m.total_length-q[6];rope_mass=m.density*stored;alpha=m.diameter**2/(4*m.width*m.packing);radius=np.sqrt(m.core_radius**2+alpha*stored);axial=m.density*(m.core_radius**2*stored+.5*alpha*stored*stored);transverse=axial/2+rope_mass*m.width*m.width/12
    if m.winding_pitch:rope_mass=0.*stored;axial=0.*stored;transverse=0.*stored;radius=w.winding_radius(m,q[6])
    result[:3,:3]+=m.dry_mass*identity;result[3:6,3:6]+=j.T@(r@np.diag(np.asarray(m.dry_inertia,dtype=q.dtype))@r.T+transverse*(identity-np.outer(axis,axis)))@j
    mapping=np.zeros((3,6),dtype=q.dtype);mapping[:,:3]=identity;mapping[:,3:6]=-w.skew(r@np.asarray(m.drum_center,dtype=q.dtype))@j;add(result,np.arange(6),mapping,rope_mass*identity)
    if m.winding_pitch:result[:7,:7]+=single_storage.mass(q[:7],m.total_length,m.core_radius,m.winding_pitch,m.winding_start_axial,np.asarray(m.axis),np.asarray(m.winding_radial),np.asarray(m.drum_center),m.density)
    if m.carriage_mass:result[:7,:7]+=carriage.delta_mass(q[:7],np.asarray(m.carriage_center),np.asarray(m.carriage_slope),m.carriage_reference_length,m.carriage_mass)
    if m.swivel_mass:result+=swivel.delta_mass(m,q)
    for which in range(3):
        index=6 if which==0 else size-2 if which==1 else size-1;coefficient=m.drum_axial_inertia+axial if which==0 else m.motor_axial_inertia if which==1 else m.gear_axial_inertia
        indices=np.array((3,4,5,index));port=np.zeros(4,dtype=q.dtype);port[:3]=axis@j;port[3]=1/radius if which==0 else 1.
        for a in range(4):
            for b in range(4):result[indices[a],indices[b]]+=coefficient*port[a]*port[b]
    if m.traverse_rotor_inertia:
        indices=np.array((3,4,5,6));port=np.zeros(4,dtype=q.dtype);port[:3]=axis@j;port[3]=m.traverse_rotor_ratio/radius
        for a in range(4):
            for b in range(4):result[indices[a],indices[b]]+=m.traverse_rotor_inertia*port[a]*port[b]
    if m.guide_axial_inertia:
        indices=np.array((3,4,5,m.guide_index));port=np.zeros(4,dtype=q.dtype)
        port[:3]=(r@swivel.spin_axis(m,q))@j;port[3]=1.
        for a in range(4):
            for b in range(4):result[indices[a],indices[b]]+=m.guide_axial_inertia*port[a]*port[b]
    if m.person_mass:
        index=size-8;pr,pj=w.rotation(q[index+3:index+6]);result[index:index+3,index:index+3]+=m.person_mass*identity;result[index+3:index+6,index+3:index+6]+=pj.T@pr@np.diag(np.asarray(m.person_inertia,dtype=q.dtype))@pr.T@pj
    if m.lower_mass:
        index=7+3*m.cells;lr,lj=w.rotation(q[index:index+3]);mapping=np.zeros((3,9),dtype=q.dtype);mapping[:,:3]=identity;mapping[:,3:6]=-w.skew(r@np.asarray(m.upper_joint,dtype=q.dtype))@j;mapping[:,6:9]=w.skew(lr@np.asarray(m.lower_joint,dtype=q.dtype))@lj
        indices=np.array((0,1,2,3,4,5,index,index+1,index+2));add(result,indices,mapping,m.lower_mass*identity);result[index:index+3,index:index+3]+=lj.T@lr@np.diag(np.asarray(m.lower_inertia,dtype=q.dtype))@lr.T@lj
    arm=r@w.outlet_local(m,q[6]);point=q[:3]+arm;outlet_rotation=-w.skew(arm)@j;outlet_length=r@np.asarray(w.outlet_slope(m),dtype=q.dtype)
    for i in range(m.cells):
        h,hp,b=w.reference_element(m,q[6],i)
        node=7+3*i;end=q[node:node+3];gradient=(end-point)/h
        for z in (.5-.5/np.sqrt(3),.5+.5/np.sqrt(3)):
            beta=1-b-z*hp
            if i==0:
                indices=np.array((0,1,2,3,4,5,6,node,node+1,node+2));mapping=np.zeros((3,10),dtype=q.dtype);mapping[:,:3]=(1-z)*identity;mapping[:,3:6]=(1-z)*outlet_rotation;mapping[:,6]=beta*gradient+(1-z)*outlet_length;mapping[:,7:10]=z*identity
            else:
                indices=np.array((6,node-3,node-2,node-1,node,node+1,node+2));mapping=np.zeros((3,7),dtype=q.dtype);mapping[:,0]=beta*gradient;mapping[:,1:4]=(1-z)*identity;mapping[:,4:7]=z*identity
            add(result,indices,mapping,.5*m.density*h*identity)
        point=end
    node=7+3*(m.cells-1);result[node:node+3,node:node+3]+=m.hook_mass*identity
    return result
