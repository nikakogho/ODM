"""Local held-guide derivative candidate, without full-port coordinate probes.

Guarded fixed attitude and held material length. Differentiate the local
3D contact point, then assemble its exact affine coordinate/velocity maps.
No constitutive change; angular lever-arm derivatives are retained.
"""
import numpy as np
from numba import njit
from experiments import variational_winding as w,variational_ports as ports,variational_compiled as compiled
from scripts import n09_rolling_guide as rolling,n09_rolling_guide_kernel as port
from scripts.variational_dissipation import quadrature_rule


@njit(cache=False)
def local(delta,relative,axis,g,rope_radius):
    depth,normal,_=rolling.surface(delta,axis,g,rope_radius)
    if depth<=0:return np.zeros(3),np.zeros(3),np.zeros((3,3))
    P=np.eye(3)-np.outer(normal,normal);t=P@relative;den=np.sqrt(t@t+g.speed_regularization**2)
    load=g.stiffness*depth;friction=-g.friction*load*t/den
    Cv=-g.friction*load*(P/den-np.outer(t,t)/den**3)
    return load*normal,friction,Cv


@njit(cache=False)
def kernel(m,q,v,g,nodes,weights,step):
    K=np.zeros((m.size,m.size));C=np.zeros_like(K);R,_=w.rotation(q[3:6]);axis=R@np.asarray(m.guide_axis)
    center=q[:3]+R@(np.asarray(g.center)+np.asarray(m.carriage_slope)*(q[6]-m.carriage_reference_length));point=q[:3]+R@w.outlet_local(m,q[6]);velocity=v[:3]
    spin=v[m.guide_index]
    for i in range(m.cells):
        endstart=7+3*i;end=q[endstart:endstart+3];endvelocity=v[endstart:endstart+3];h,_,_=w.reference_element(m,q[6],i)
        for k in range(len(nodes)):
            z=(nodes[k]+1)/2;measure=weights[k]*h/2;delta=(1-z)*point+z*end-center
            u=np.cross(axis,delta);relative=(1-z)*velocity+z*endvelocity-v[:3]-spin*u
            elastic,friction,Cv=local(delta,relative,axis,g,m.diameter/2)
            # Inactive samples more than the derivative stencil from contact
            # have identically zero local derivatives.
            depth,_,_=rolling.surface(delta,axis,g,m.diameter/2)
            if depth < -2*step:continue
            E=np.zeros((3,3));F=np.zeros((3,3))
            for j in range(3):
                d=np.zeros(3);d[j]=step;dr=-spin*np.cross(axis,d)
                ep,fp,_=local(delta+d,relative+dr,axis,g,m.diameter/2)
                em,fm,_=local(delta-d,relative-dr,axis,g,m.diameter/2)
                E[:,j]=(ep-em)/(2*step);F[:,j]=(fp-fm)/(2*step)
            ids=np.empty(10,dtype=np.int64);B=np.zeros((3,10))
            for j in range(3):
                ids[j]=j;B[j,j]=-1.
                ids[3+j]=7+3*(i-1)+j if i else j;B[j,3+j]=1-z
                ids[6+j]=endstart+j;B[j,6+j]=z
            ids[9]=m.guide_index;G=B.copy();G[:,9]=-u
            kk=measure*(B.T@E@B+G.T@F@B);cc=measure*(G.T@Cv@G)
            # Guide generalized torque is -cross(axis,delta) dot friction.
            for j in range(10):kk[9,j]-=measure*np.cross(axis,B[:,j])@friction
            for j in range(10):
                for k2 in range(10):K[ids[j],ids[k2]]+=kk[j,k2];C[ids[j],ids[k2]]+=cc[j,k2]
        point=end;velocity=endvelocity
    speed=v[m.guide_index];t=np.tanh(speed/g.bearing_speed_regularization)
    C[m.guide_index,m.guide_index]-=g.bearing_viscous+g.bearing_coulomb/g.bearing_speed_regularization*(1-t*t)
    return K,C


def evaluate(m,env,state,fixed,step=1e-7):
    from scripts.n09_held_tangent import applicable
    if type(env) is not rolling.Environment or not applicable(m,env,state,fixed) or not 1e-9<=step<=1e-6:raise ValueError('Guarded held-guide local derivative')
    q=np.asarray(state.q);v=np.asarray(state.v)
    if np.any(v[3:6]!=0.) or v[6]!=0.:raise ValueError('Fixed attitude and held material speed required')
    nodes,weights=quadrature_rule(env.order)
    return kernel(compiled.parameters(m.mechanical),q,v,port.parameters(env.guide),nodes,weights,step)
