"""Colored local derivatives plus an explicit global rotor-reaction row."""
from functools import lru_cache
from types import SimpleNamespace
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import lsmr
from numba import njit
from simulation.scripts.r13_bordered_radau import Factor
from simulation.scripts import r13_penalty_jacobian_probe as g


@lru_cache(maxsize=16)
def structure(count):
    n=3*count; rows=[]; columns=[]; groups=[]
    for kind in (0,1):
        for node in range(count):
            if kind==0:
                targets=[3*i+j for i in range(max(0,node-1),min(count,node+2)) for j in range(3)]
                targets += [n+3*i+j for i in (node-1,node) if 0<=i<count-1 for j in range(3)]
            else:
                targets=([3*i+j for i in (node,node+1) for j in range(3)] if node<count-1 else [])
                targets += [n+3*node+j for j in range(3)]
            for component in range(3):
                rows.extend(targets); columns.extend([kind*n+3*node+component]*len(targets))
                groups.extend([kind*9+component*3+node%3]*len(targets))
    result=tuple(np.array(a,dtype=int) for a in (rows,columns,groups))
    for a in result: a.flags.writeable=False
    return result


@njit(cache=False)
def rotor_row(z,x,dt,rest,radius,stiffness,inertia,rho,pinned):
    count=len(x); n=3*count
    velocity=z[:n].reshape(count,3).copy()
    for i in range(count):
        if pinned[i]: velocity[i]=0.
    new=x+dt*velocity; impulses=z[n:2*n].reshape(count,3)*rho[:,None]
    row=np.zeros(2*n); R=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,0.]])
    for i in range(count-1):
        w,normal,dweight,_,_,_=g.geometry(new[i],new[i+1],rest[i],stiffness,radius)
        point=w[0]*new[i]+w[1]*new[i+1]; arm=R@point
        for b in range(2):
            if pinned[i+b]: continue
            dpoint=w[b]*np.eye(3)+np.outer(new[i+1]-new[i],dweight[b])
            row[3*(i+b):3*(i+b+1)]+=radius/inertia*dt*(R@dpoint).T@impulses[i]
        row[n+3*i:n+3*(i+1)]=radius/inertia*rho[i]*arm
    return row


@njit(cache=False)
def impulse_derivatives(z,x,dt,rest,radius,stiffness,mu,rho,pinned):
    count=len(x); n=3*count; velocity=z[:n].reshape(count,3).copy()
    for i in range(count):
        if pinned[i]: velocity[i]=0.
    new=x+dt*velocity; spin=z[2*n+1]/radius; q=z[n:2*n].reshape(count,3)
    matrices=np.zeros((count,3,3)); weights=np.zeros((count,2)); column=np.zeros(2*n+4)
    velocity_blocks=np.zeros((count,2,3,3)); I=np.eye(3); S=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,0.]])
    for i in range(count-1):
        w,normal,dweight,dnormal,pressure,k=g.geometry(new[i],new[i+1],rest[i],stiffness,radius)
        weights[i]=w; point=w[0]*new[i]+w[1]*new[i+1]; arm=np.array([-point[1],point[0],0.])
        relative=w[0]*velocity[i]+w[1]*velocity[i+1]-spin*arm
        P=np.eye(3)-np.outer(normal,normal); proposed=P@(q[i]-relative)
        length=np.sqrt(np.dot(proposed,proposed)); bound=mu*pressure*dt/rho[i]
        unit=np.zeros(3)
        if bound<=0: full=np.zeros((3,3))
        elif length>=bound*(1-1e-12):
            # At floating-point proximity to the nonsmooth boundary use the
            # exterior limiting generalized derivative. The residual projection
            # itself remains exact; this is not a friction regularization.
            unit=proposed/length; full=min(1.,bound/length)*(I-np.outer(unit,unit))
        else: full=I
        D=full@P
        matrices[i]=np.eye(3)-D; column[n+3*i:n+3*(i+1)]=-D@arm/radius
        vector=q[i]-relative
        for b in range(2):
            if pinned[i+b]: continue
            dpoint=dt*(w[b]*I+np.outer(new[i+1]-new[i],dweight[b]))
            drelative=w[b]*I+dt*np.outer(velocity[i+1]-velocity[i],dweight[b])-spin*S@dpoint
            proposed_derivative=-(np.dot(normal,vector)*I+np.outer(normal,vector))@(dt*dnormal[b])-P@drelative
            dbound=-mu*dt/rho[i]*k*w[b]*normal*dt if pressure>0 else np.zeros(3)
            velocity_blocks[i,b]=-full@proposed_derivative-np.outer(unit,dbound)
    matrices[-1]=np.eye(3); column[2*n+1]=1.
    return matrices,weights,column,velocity_blocks


def jacobian(fun,z,x,dt,rest,radius,stiffness,inertia,rho,relative_step=1e-7,pinned=None,inverse=None,mu=None):
    count=len(x); n=3*count; rows,cols,groups=structure(count); data=np.zeros(len(rows))
    steps=relative_step*(1+abs(z)); node=np.arange(2*n)//3%count
    colors=(np.arange(2*n)//n)*9+(np.arange(2*n)%3)*3+node%3
    analytic=inverse is not None and mu is not None
    for group in range(9 if analytic else 18):
        selected=np.flatnonzero(colors==group)
        if not len(selected): continue
        plus=z.copy(); minus=z.copy(); plus[selected]+=steps[selected]; minus[selected]-=steps[selected]
        difference=fun(plus)-fun(minus); mask=groups==group
        data[mask]=difference[rows[mask]]/(2*steps[cols[mask]])
    mask=np.zeros(count,dtype=np.bool_) if pinned is None else pinned
    omega=2*n+1
    if analytic:
        matrices,weights,column,velocity_blocks=impulse_derivatives(z,x,dt,rest,radius,stiffness,mu,rho,mask)
        selected=np.flatnonzero((cols<n)&(rows>=n)); edge=(rows[selected]-n)//3; endpoint=cols[selected]//3-edge
        data[selected]=velocity_blocks[edge,endpoint,(rows[selected]-n)%3,cols[selected]%3]
        selected=np.flatnonzero(cols>=n); edge=(cols[selected]-n)//3; component=cols[selected]%3; target=rows[selected]
        contact=target>=n
        data[selected[contact]]=matrices[edge[contact],(target[contact]-n)%3,component[contact]]
        momentum=~contact; node=target[momentum]//3; e=edge[momentum]
        data[selected[momentum]]=-inverse[node]*weights[e,node-e]*rho[e]*(target[momentum]%3==component[momentum])
    else:
        plus=z.copy(); minus=z.copy(); plus[omega]+=steps[omega]; minus[omega]-=steps[omega]
        column=(fun(plus)-fun(minus))/(2*steps[omega])
    global_row=rotor_row(z,x,dt,rest,radius,stiffness,inertia,rho,mask)
    rr=np.r_[rows,np.arange(2*n),np.full(2*n,omega),np.arange(2*n,2*n+4)]
    cc=np.r_[cols,np.full(2*n,omega),np.arange(2*n),np.arange(2*n,2*n+4)]
    values=np.r_[data,column[:2*n],global_row,np.ones(4)]
    result=sparse.csc_matrix((values,(rr,cc)),shape=(2*n+4,2*n+4)); result.eliminate_zeros()
    return result


class NewtonFailure(RuntimeError):
    """Owned algebraic failure witness; never an accepted physical state."""
    def __init__(self, message, z, residual, iteration, correction=None, linear_residual=None):
        super().__init__(message)
        self.witness = dict(iteration=int(iteration), iterate=z.copy(), residual=residual.copy(),
                            maximum_residual_index=int(np.argmax(abs(residual))),
                            maximum_residual=float(np.max(abs(residual))),
                            residual_norm=float(np.linalg.norm(residual)),
                            correction=None if correction is None else correction.copy(),
                            linear_residual=linear_residual)


def solve(fun,initial,x,dt,rest,radius,stiffness,inertia,rho,tolerance,pinned=None,inverse=None,mu=None):
    z=initial.copy(); residual=fun(z)
    for iteration in range(60):
        if np.max(abs(residual))<=tolerance:
            return SimpleNamespace(x=z,message='Certified monolithic Newton root',iterations=iteration)
        J=jacobian(fun,z,x,dt,rest,radius,stiffness,inertia,rho,pinned=pinned,inverse=inverse,mu=mu)
        try: correction=Factor(J).solve(-residual)
        except (np.linalg.LinAlgError,ValueError):
            # Minimum-norm Newton correction for redundant reaction directions.
            # This changes the algebraic solve, not the physical contact law.
            correction=lsmr(J,-residual,atol=1e-12,btol=1e-12,maxiter=2000)[0]
        if np.any(~np.isfinite(correction)): raise NewtonFailure('Nonfinite monolithic Newton correction',z,residual,iteration)
        linear_residual=float(np.max(abs(J@correction+residual)))
        old_norm=np.linalg.norm(residual)
        for power in range(30):
            candidate=z+correction*2.**(-power); value=fun(candidate)
            if np.linalg.norm(value)<old_norm or np.max(abs(value))<=tolerance:
                z=candidate; residual=value; break
        else: raise NewtonFailure('Monolithic Newton line search failed',z,residual,iteration,correction,linear_residual)
    raise NewtonFailure('Monolithic Newton iteration budget exceeded',z,residual,60)
