"""Optional independent sparse SOCP for frozen cylindrical Coulomb contact."""
import numpy as np
from scipy import sparse
import clarabel


def solve(x,v,omega,inverse_mass,inertia,normals,weights,normal_force,mu,dt):
    active=np.flatnonzero(normal_force*mu*dt>0); count=len(active)
    impulses=np.zeros_like(normals)
    if not count: return impulses,{'status':'NoContact','iterations':0,'solve_s':0.}
    basis=np.zeros((count,2,3)); basis[:,0,0]=-normals[active,1]; basis[:,0,1]=normals[active,0]; basis[:,1,2]=1.
    if np.any(abs(normals[active,2])>1e-12): raise ValueError('Cylinder side normals required')
    J=sparse.lil_matrix((2*count,v.size)); u=np.zeros(2*count)
    for k,i in enumerate(active):
        w=weights[i]; p=(1-w)*x[i]+w*x[i+1]; arm=np.array([-p[1],p[0],0.])
        J[2*k:2*k+2,3*i:3*i+3]=(1-w)*basis[k]
        J[2*k:2*k+2,3*(i+1):3*(i+1)+3]=w*basis[k]
        u[2*k:2*k+2]=basis[k]@arm
    J=J.tocsc(); W=(J@sparse.diags(np.repeat(inverse_mass,3))@J.T).tocsc()
    q=J@v.ravel()-omega*u; bounds=mu*normal_force[active]*dt; scale=max(bounds)
    cost=max(float(max(abs(q)))*scale,float(max(W.diagonal()+u*u/inertia))*scale**2,1e-30)
    P=sparse.block_diag((W,sparse.csc_matrix([[1/inertia]])),format='csc')*scale**2/cost
    A=sparse.lil_matrix((1+3*count,2*count+1)); b=np.zeros(1+3*count)
    A[0,:2*count]=-u; A[0,-1]=1.
    for k in range(count):
        b[1+3*k]=bounds[k]/scale; A[2+3*k,2*k]=-1.; A[3+3*k,2*k+1]=-1.
    settings=clarabel.DefaultSettings(); settings.verbose=False; settings.max_iter=200
    settings.tol_gap_abs=1e-14; settings.tol_gap_rel=1e-12; settings.tol_feas=1e-12; settings.time_limit=10.
    solver=clarabel.DefaultSolver(sparse.triu(P).tocsc(),np.r_[q,0.]*scale/cost,A.tocsc(),b,
        [clarabel.ZeroConeT(1)]+[clarabel.SecondOrderConeT(3) for _ in active],settings)
    result=solver.solve()
    if str(result.status) not in ('Solved','AlmostSolved'): raise RuntimeError('Independent SOCP: '+str(result.status))
    values=np.array(result.x[:2*count]).reshape(-1,2)*scale
    # Feasible seed only. The caller must certify the final shared state itself.
    values*=np.minimum(1.,bounds/np.maximum(np.linalg.norm(values,axis=1),1e-300))[:,None]
    from simulation.scripts.r13_semismooth_friction import solve as refine
    refined,certificate=refine(W,q,u,inertia,bounds,values.ravel(),tolerance=1e-11)
    values=refined.reshape(-1,2)
    for k,i in enumerate(active): impulses[i]=values[k]@basis[k]
    return impulses,{'status':str(result.status),'iterations':result.iterations,'solve_s':result.solve_time,'refinement':certificate}
