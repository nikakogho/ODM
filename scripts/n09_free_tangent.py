"""Branch-consistent cable-force tangent for fixed-attitude free payout.

The motion RHS and unilateral material law do not change. For a solver
Jacobian only, finite-difference the remaining force/inertia terms while the
cable force is frozen, then add the analytical active-branch cable derivative.
Not applicable to held shaft ports, free attitudes or arbitrary environments.
"""
import numpy as np
from experiments import variational_environment as e
from scripts import n04_model as a,physical_increment_jacobian as numerical


def applicable(m,env,drive,fixed):
    mm=m.mechanical;rotations={3,4,5}
    if mm.person_mass:rotations.update(range(mm.size-5,mm.size-2))
    return drive.mode=='free' and not mm.lower_mass and not mm.swivel_mass and rotations.issubset(fixed) and type(env) is e.Environment


def cable_port(m,env,q,v,derivatives=True):
    """Generalized elastic + existing strain-viscous force and its q/v blocks.

    Derivative rows/columns for rotating-body attitudes must not be used:
    point Jacobians are constant only on the stated fixed-attitude subspace.
    """
    mm=m.mechanical;q=np.asarray(q);v=np.asarray(v);points,maps=a.w.kinematics(mm,q)[3:]
    F=np.zeros(mm.size);K=np.zeros((mm.size,mm.size));C=np.zeros_like(K)
    eta=env.dissipation.strain_viscosity
    for i in range(mm.cells):
        h,hp,_=a.w.reference_element(mm,q[6],i)
        edge=points[i+1]-points[i];length=np.linalg.norm(edge)
        if length<=h:continue
        n=edge/length;B=maps[i+1]-maps[i];dv=B@v;stretch=length/h
        rate=n@dv/h-stretch*hp/h*v[6];elastic=mm.ea*(stretch-1);load=max(0.,elastic+eta*rate)
        F-=B.T@(load*n);F[6]+=hp*(stretch*load-.5*mm.ea*(stretch-1)**2)
        if not derivatives:continue
        P=np.eye(3)-np.outer(n,n);dl=n@B/h;dl[6]-=stretch*hp/h
        dr=(P@dv)@B/(length*h)-hp/h*v[6]*dl
        dr[6]+=-(n@dv)*hp/h**2+stretch*hp**2/h**2*v[6]
        du=n@B/h;du[6]-=stretch*hp/h
        dqload=mm.ea*dl+eta*dr if load>0 else np.zeros(mm.size)
        dvload=eta*du if load>0 else np.zeros(mm.size)
        K-=B.T@(np.outer(n,dqload)+load/length*P@B);C-=B.T@np.outer(n,dvload)
        K[6]+=hp*((load-elastic)*dl+stretch*dqload);C[6]+=hp*stretch*dvload
    return F,K,C


class Derivative:
    def __init__(self,m,env,drive,fixed):
        if not applicable(m,env,drive,fixed):raise ValueError('Fixed-attitude free-payout tangent contract required')
        self.m=m;self.env=env;self.fixed=fixed;self.frozen=np.zeros(m.mechanical.size)
        def correction(q,v):return self.frozen-cable_port(m,env,q,v,False)[0],(0.,0.)
        self.origin,self.linear,self.finish=a.d.interval(m,drive,isolated=True,clutch_capacity=0.,brake_capacity=0.,environment=env,fixed=fixed,friction=correction)
        self.active=[i for i in range(m.mechanical.size) if i not in fixed];self.n=len(self.active)
        if self.n!=self.linear.coordinate_count:raise ValueError('No hidden shaft constraints allowed')

    def evaluate(self,t,z,origin,relative_step=1e-6,before_call=None):
        if not np.array_equal(origin,self.origin):raise ValueError('Exact interval origin required')
        drive=self.finish(origin+z,t,check=False);q=np.array(drive.q);v=np.array(drive.v)
        self.frozen,K,C=cable_port(self.m,self.env,q,v)
        def linear(t,x):
            if before_call is not None:before_call(t)
            return self.linear(origin+x)
        J=numerical.evaluate(linear,t,z,origin,relative_step)
        active=self.active;n=self.n;M=a.w.mass(self.m.mechanical,q)[np.ix_(active,active)]
        J[n:2*n,:n]+=np.linalg.solve(M,K[np.ix_(active,active)])
        J[n:2*n,n:2*n]+=np.linalg.solve(M,C[np.ix_(active,active)])
        return J
