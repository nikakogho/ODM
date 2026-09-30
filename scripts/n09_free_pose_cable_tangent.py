"""Branch-consistent cable Jacobian for held-material, freely rotating bodies.

Derivative only: retain the same physical RHS. Freeze/subtract the cable port
while differentiating remaining mechanics, then add its active-branch tangent.
Unlike the fixed-attitude predecessor, retain derivative-of-point-map terms.
"""
import numpy as np
from numba import njit
from experiments import variational_winding as w,variational_compiled as compiled,variational_ports as ports,variational_environment as e
from scripts import n04_model as a,n09_free_tangent as cable,n09_rolling_guide as rolling,physical_increment_jacobian as numerical


@njit(cache=False)
def force_kernel(mm,q,v,eta):
    points,maps=w.kinematics(mm,q)[3:];F=np.zeros(mm.size)
    for i in range(mm.cells):
        h,hp,_=w.reference_element(mm,q[6],i);edge=points[i+1]-points[i];length=np.sqrt(edge@edge)
        if length<=h:continue
        n=edge/length;B=maps[i+1]-maps[i];stretch=length/h
        rate=(n@(B@v))/h-stretch*hp/h*v[6];load=max(0.,mm.ea*(stretch-1)+eta*rate)
        F-=B.T@(load*n);F[6]+=hp*(stretch*load-.5*mm.ea*(stretch-1)**2)
    return F


def blocks(m,env,q,v):
    base=env.base if type(env) is rolling.Environment else env;mm=m.mechanical
    F,K,C=cable.cable_port(m,base,q,v)
    # Only the first element's point map depends on carrier attitude. Person
    # springs remain in the unchanged environment, not this cable subtraction.
    points,maps=w.kinematics(mm,q)[3:];edge=points[1]-points[0];length=np.linalg.norm(edge);h,_,_=w.reference_element(mm,q[6],0)
    if length>h:
        n=edge/length;B=maps[1]-maps[0];eta=base.dissipation.strain_viscosity;load=max(0.,mm.ea*(length/h-1)+eta*(n@(B@v))/h)
        for j in range(3,6):
            z=np.asarray(q,dtype=complex);z[j]+=1e-25j;mapsz=w.kinematics(mm,z)[4];dB=(mapsz[1]-mapsz[0]).imag/1e-25
            extra=eta*(n@(dB@v))/h if load>0 else 0.
            K[:,j]-=dB.T@(load*n)+B.T@(n*extra)
    return F,K,C


def applicable(m,env,state,fixed):
    base=env.base if type(env) is rolling.Environment else env
    return state.mode in ('both','brake') and m.mechanical.lower_mass==0 and not m.mechanical.swivel_mass and type(base) is e.Environment


class Derivative:
    def __init__(self,m,env,drive,fixed,capacities):
        if not applicable(m,env,drive,fixed) or not drive.isolated:raise ValueError('Isolated fixed-material cable derivative scope required')
        self.m=m;self.env=env;self.fixed=fixed;self.frozen=np.zeros(m.mechanical.size)
        base=env.base if type(env) is rolling.Environment else env;self.eta=base.dissipation.strain_viscosity;self.params=compiled.parameters(m.mechanical)
        def correction(q,v):return self.frozen-force_kernel(self.params,q,v,self.eta),(0.,0.)
        self.origin,self.linear,self.finish=a.d.interval(m,drive,isolated=True,clutch_capacity=capacities[0],brake_capacity=capacities[1],
            environment=env,fixed=fixed,friction=correction,_event_probe=True)
        system=ports.Sticking(m.mechanical,np.asarray(drive.q),np.asarray(drive.v),brake=True,clutch=drive.mode=='both',fixed=fixed)
        self.active=system.active;self.n=len(self.active)
        if self.n!=self.linear.coordinate_count:raise ValueError('Constant held-material reduction required')

    def evaluate(self,t,z,origin,step=1e-6,before_call=None):
        if not np.array_equal(origin,self.origin):raise ValueError('Exact interval origin required')
        d=self.finish(origin+z,t,check=False);q=np.asarray(d.q);v=np.asarray(d.v)
        self.frozen,K,C=blocks(self.m,self.env,q,v)
        def linear(time,x):
            if before_call is not None:before_call(time)
            return self.linear(origin+x)
        J=numerical.evaluate(linear,t,z,origin,step);active=self.active;n=self.n
        M=compiled.mass(self.params,q)[np.ix_(active,active)]
        J[n:2*n,:n]+=np.linalg.solve(M,K[np.ix_(active,active)])
        J[n:2*n,n:2*n]+=np.linalg.solve(M,C[np.ix_(active,active)])
        return J
