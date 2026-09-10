"""Exact Schur solve exploiting the cable's tridiagonal consistent-mass block."""
import numpy as np
from numba import njit


@njit(cache=True)
def kernel(matrix,rhs,cells):
    size=matrix.shape[0];global_size=size-3*cells;columns=rhs.shape[1];indices=np.empty(global_size,dtype=np.int64)
    for i in range(7):indices[i]=i
    for i in range(7,global_size):indices[i]=i+3*cells
    common=np.empty((global_size,global_size));coupling=np.empty((global_size,3*cells));right=np.empty((global_size,columns))
    for i in range(global_size):
        for j in range(global_size):common[i,j]=matrix[indices[i],indices[j]]
        for j in range(3*cells):coupling[i,j]=matrix[indices[i],7+j]
        for j in range(columns):right[i,j]=rhs[indices[i],j]
    diagonal=np.empty(cells);off=np.empty(max(0,cells-1));combined=np.empty((cells,3*(global_size+columns)))
    for i in range(cells):
        diagonal[i]=matrix[7+3*i,7+3*i]
        if i<cells-1:off[i]=matrix[7+3*i,10+3*i]
        for axis in range(3):
            for j in range(global_size):combined[i,axis*(global_size+columns)+j]=coupling[j,3*i+axis]
            for j in range(columns):combined[i,axis*(global_size+columns)+global_size+j]=rhs[7+3*i+axis,j]
    for i in range(1,cells):
        factor=off[i-1]/diagonal[i-1];diagonal[i]-=factor*off[i-1];combined[i]-=factor*combined[i-1]
    combined[cells-1]/=diagonal[cells-1]
    for i in range(cells-2,-1,-1):combined[i]=(combined[i]-off[i]*combined[i+1])/diagonal[i]
    response=np.empty((3*cells,global_size));particular=np.empty((3*cells,columns))
    for i in range(cells):
        for axis in range(3):
            for j in range(global_size):response[3*i+axis,j]=combined[i,axis*(global_size+columns)+j]
            for j in range(columns):particular[3*i+axis,j]=combined[i,axis*(global_size+columns)+global_size+j]
    solution=np.linalg.solve(common-coupling@response,right-coupling@particular);free=particular-response@solution;result=np.empty_like(rhs)
    for i in range(global_size):result[indices[i]]=solution[i]
    for i in range(3*cells):result[7+i]=free[i]
    return result


def solve(matrix,rhs,cells):
    matrix=np.asarray(matrix,dtype=float);rhs=np.asarray(rhs,dtype=float)
    if type(cells) is not int or cells<1 or matrix.ndim!=2 or matrix.shape[0]!=matrix.shape[1] or matrix.shape[0]<9+3*cells or rhs.ndim not in (1,2) or rhs.shape[0]!=len(matrix) or not np.all(np.isfinite(matrix)) or not np.all(np.isfinite(rhs)):raise ValueError('Complete finite cable mass system')
    block=matrix[7:7+3*cells,7:7+3*cells];scalar=block[::3,::3];expected=np.kron(np.diag(np.diag(scalar))+np.diag(np.diag(scalar,1),1)+np.diag(np.diag(scalar,-1),-1),np.eye(3))
    if not np.allclose(block,expected,rtol=1e-13,atol=1e-18) or not np.allclose(matrix,matrix.T,rtol=1e-13,atol=1e-18):raise ValueError('Expected isotropic tridiagonal cable mass block')
    result=kernel(matrix,rhs[:,None] if rhs.ndim==1 else rhs,cells)
    return result[:,0] if rhs.ndim==1 else result
