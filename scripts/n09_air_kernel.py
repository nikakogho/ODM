"""Local compiled quadrature of the existing still-air cable/projectile drag."""
import numpy as np
from numba import njit
from experiments import variational_compiled as compiled,variational_winding as w
from scripts.variational_dissipation import quadrature_rule


@njit(cache=False)
def kernel(m,q,v,rho,cd_transverse,cd_axial,hook_area,nodes,weights):
    force=np.zeros(m.size);heat=0.;r,j=w.rotation(q[3:6]);arm=r@w.outlet_local(m,q[6]);omega=j@v[3:6];outlet_length=r@w.outlet_slope(m)
    point=q[:3]+arm;velocity=v[:3]+np.cross(omega,arm)+outlet_length*v[6]
    for i in range(m.cells):
        h,hp,b=w.reference_element(m,q[6],i)
        k=7+3*i;end=q[k:k+3];end_v=v[k:k+3];edge=end-point;length=np.sqrt(edge@edge)
        if length>1e-14:
            tangent=edge/length;gradient=edge/h
            for index in range(len(nodes)):
                z=(nodes[index]+1)/2;beta=1-b-z*hp
                material=(1-z)*velocity+z*end_v+beta*v[6]*gradient
                axial=(material@tangent)*tangent;normal=material-axial
                load=-.25*weights[index]*rho*m.diameter*length*(cd_transverse*np.sqrt(normal@normal)*normal+cd_axial*np.sqrt(axial@axial)*axial)
                force[k:k+3]+=z*load
                if i>0:force[k-3:k]+=(1-z)*load
                else:
                    force[:3]+=(1-z)*load;force[3:6]+=(-w.skew(arm)@j).T@((1-z)*load)
                    force[6]+=(1-z)*(outlet_length@load)
                force[6]+=beta*(gradient@load);heat-=load@material
        point=end;velocity=end_v
    load=-.5*rho*hook_area*np.sqrt(velocity@velocity)*velocity
    force[7+3*(m.cells-1):7+3*m.cells]+=load;heat-=load@velocity
    return force,heat


def evaluate(m,q,v,p,order=4):
    nodes,weights=quadrature_rule(order)
    return kernel(compiled.parameters(m),np.asarray(q,dtype=float),np.asarray(v,dtype=float),
        float(p.air_density),float(p.transverse_cd),float(p.axial_cd),float(p.hook_cd_area),nodes,weights)
