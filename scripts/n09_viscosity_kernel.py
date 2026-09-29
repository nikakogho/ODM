"""Local compiled form of the existing viscosity law; no constitutive change."""
import numpy as np
from numba import njit
from experiments import variational_compiled as compiled,variational_winding as w


@njit(cache=False)
def kernel(m,q,v,eta):
    force=np.zeros(m.size);heat=0.;r,j=w.rotation(q[3:6]);arm=r@w.outlet_local(m,q[6]);omega=j@v[3:6];outlet_length=r@w.outlet_slope(m)
    point=q[:3]+arm;velocity=v[:3]+np.cross(omega,arm)+outlet_length*v[6]
    for i in range(m.cells):
        h,hp,_=w.reference_element(m,q[6],i)
        k=7+3*i;end=q[k:k+3];end_v=v[k:k+3];edge=end-point;length=np.sqrt(edge@edge)
        stretch=length/h
        if stretch>1:
            normal=edge/length;rate=normal@(end_v-velocity)/h-stretch*hp/h*v[6]
            viscous=max(-m.ea*(stretch-1),eta*rate);load=viscous*normal
            force[k:k+3]-=load
            if i>0:force[k-3:k]+=load
            else:
                force[:3]+=load;force[3:6]+=(-w.skew(arm)@j).T@load
                force[6]+=outlet_length@load
            force[6]+=hp*viscous*stretch;heat+=h*viscous*rate
        point=end;velocity=end_v
    return force,heat


def evaluate(m,q,v,eta):return kernel(compiled.parameters(m),np.asarray(q,dtype=float),np.asarray(v,dtype=float),float(eta))
