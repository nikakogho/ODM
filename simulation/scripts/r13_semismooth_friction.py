"""Sparse semismooth refinement of a frozen Coulomb kinetic-energy problem.

W is rope tangential mobility; shaft coupling is u*u.T/inertia. No law change,
hidden warm memory, or relaxed residual criterion. Experimental only.
"""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve


def solve(W,q,u,inertia,bounds,initial,tolerance=1e-10,max_iterations=40):
    W=sparse.csc_matrix(W); q=np.asarray(q); u=np.asarray(u); bounds=np.asarray(bounds)
    count=len(bounds); value=np.asarray(initial).copy().reshape(-1)
    if W.shape!=(2*count,2*count) or q.shape!=(2*count,) or u.shape!=q.shape or value.shape!=q.shape: raise ValueError('inconsistent contact shapes')
    if inertia<=0 or np.any(bounds<0) or tolerance<=0: raise ValueError('invalid contact parameters')
    diagonal=(W.diagonal()+u*u/inertia).reshape(-1,2).max(axis=1)
    if np.any(diagonal<=0): raise ValueError('positive contact mobility required')
    gamma=np.repeat(1/diagonal,2); identity=sparse.eye(2*count,format='csc')
    def evaluate(j,derivative=False):
        trial=(j-gamma*(W@j+q+u*np.dot(u,j)/inertia)).reshape(-1,2)
        lengths=np.linalg.norm(trial,axis=1); factors=np.minimum(1.,bounds/np.maximum(lengths,1e-300))
        projected=trial*factors[:,None]; residual=j-projected.ravel()
        norm=float(np.max(np.linalg.norm(residual.reshape(-1,2),axis=1)*diagonal))
        if not derivative: return residual,norm
        blocks=[]
        for i in range(count):
            if lengths[i]<=bounds[i]: blocks.append(np.eye(2))
            elif bounds[i]==0: blocks.append(np.zeros((2,2)))
            else:
                direction=trial[i]/lengths[i]
                blocks.append(factors[i]*(np.eye(2)-np.outer(direction,direction)))
        D=sparse.block_diag(blocks,format='csc'); DG=D@sparse.diags(gamma)
        K=sparse.bmat([[identity-D+DG@W,sparse.csc_matrix((DG@u/inertia)[:,None])],
                      [sparse.csc_matrix(-u[None,:]),sparse.csc_matrix([[1.]])]],format='csc')
        return residual,norm,K
    for iteration in range(max_iterations):
        residual,norm,K=evaluate(value,True)
        if norm<=tolerance: break
        change=spsolve(K,np.r_[-residual,0.])[:-1]
        if np.any(~np.isfinite(change)): raise RuntimeError('Nonfinite semismooth Newton step')
        for half in range(30):
            candidate=value+change*2.**(-half)
            if evaluate(candidate)[1]<norm: value=candidate; break
        else: raise RuntimeError('Semismooth residual line search failed')
    # A feasible final seed is mandatory, even when the nonlinear residual is small.
    pairs=value.reshape(-1,2); lengths=np.linalg.norm(pairs,axis=1)
    pairs*=np.minimum(1.,bounds/np.maximum(lengths,1e-300))[:,None]
    residual,norm=evaluate(value)
    if norm>tolerance: raise RuntimeError(f'Semismooth final certificate failed: {norm:.6g} m/s')
    return value,{'residual':norm,'iterations':iteration+1}
