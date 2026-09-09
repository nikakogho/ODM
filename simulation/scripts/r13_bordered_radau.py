"""Verified band-plus-four-border linear algebra for this fixed-axis model.

Uses the pinned SciPy Radau implementation's LU hooks. No numerical damping,
force law, or convergence threshold is changed by this factorization.
"""
import numpy as np
from scipy import sparse
from scipy.integrate import Radau
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import get_lapack_funcs


class Factor:
    def __init__(self,A):
        size=A.shape[0]
        if A.shape!=(size,size) or (size-4)%6: raise ValueError('Expected rope states and four border states')
        n=(size-4)//2; core=2*n; self.core=core; self.dtype=A.dtype
        self.order=np.r_[np.column_stack((np.arange(n).reshape(-1,3),n+np.arange(n).reshape(-1,3))).ravel(),np.arange(core,size)]
        self.original=A.tocsc(); self.norm=float(np.max(np.asarray(abs(A).sum(axis=1))))
        matrix=A[self.order,:][:,self.order].tocsc(); matrix.sum_duplicates()
        local=matrix[:core,:core].tocoo(); width=11
        if np.any((abs(local.row-local.col)>width)&(local.data!=0)): raise ValueError('Unexpected nonlocal rope coupling')
        ab=np.zeros((3*width+1,core),dtype=A.dtype)
        ab[2*width+local.row-local.col,local.col]=local.data
        factor,self.solve_band=get_lapack_funcs(('gbtrf','gbtrs'),(ab,))
        self.lu,self.pivots,info=factor(ab,width,width,overwrite_ab=True)
        if info: raise np.linalg.LinAlgError(f'Banded factorization failed: {info}')
        self.C=matrix[core:,:core].toarray()
        self.X=self.band(matrix[:core,core:].toarray())
        self.small=lu_factor(matrix[core:,core:].toarray()-self.C@self.X)

    def band(self,b):
        answer,info=self.solve_band(self.lu,11,11,np.asarray(b,dtype=self.dtype),self.pivots)
        if info: raise np.linalg.LinAlgError(f'Banded solve failed: {info}')
        return answer

    def solve(self,b):
        rhs=np.asarray(b,dtype=self.dtype); ordered=rhs[self.order]
        provisional=self.band(ordered[:self.core])
        last=lu_solve(self.small,ordered[self.core:]-self.C@provisional)
        first=provisional-self.X@last; combined=np.concatenate((first,last),axis=0)
        answer=np.empty_like(combined); answer[self.order]=combined
        residual=np.max(abs(self.original@answer-rhs)); scale=np.max(abs(rhs))+self.norm*np.max(abs(answer))
        if not np.all(np.isfinite(answer)) or residual>1e-10*max(scale,1e-300): raise np.linalg.LinAlgError('Bordered linear solve failed backward-error check')
        return answer


class BorderedRadau(Radau):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if not sparse.issparse(self.J): raise ValueError('Sparse physical Jacobian required')
        def lu(A):
            self.nlu+=1
            return Factor(A)
        self.lu=lu; self.solve_lu=lambda factor,b:factor.solve(b)
