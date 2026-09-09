"""Direct sparse assembly of the unchanged fixed-carrier physical Jacobian."""
from functools import lru_cache
import numpy as np
from scipy import sparse


@lru_cache(maxsize=16)
def band_indices(n):
    rows=[]; cols=[]; slots=[]
    for offset in range(-5,6):
        column=np.arange(max(0,-offset),min(n,n-offset))
        rows.append(column+offset); cols.append(column); slots.append(np.full(len(column),5+offset))
    result=tuple(np.concatenate(parts) for parts in (rows,cols,slots))
    for value in result: value.flags.writeable=False
    return result


def assemble(conservative,contact,mass,inertia,torque,pinned):
    n=3*len(mass); size=2*n+4; br,bc,bs=band_indices(n); linear=np.arange(n)
    rows=[]; cols=[]; values=[]
    def add(r,c,v):
        r,c,v=np.broadcast_arrays(np.asarray(r,dtype=int),np.asarray(c,dtype=int),np.asarray(v,dtype=float))
        rows.append(r.ravel()); cols.append(c.ravel()); values.append(v.ravel())
    inverse=np.repeat(1/mass,3)
    add(linear,n+linear,1.)
    add(n+br,bc,(conservative+contact[3])[bs,bc]*inverse[br])
    add(n+br,n+bc,contact[4][bs,bc]*inverse[br])
    add(n+linear,2*n+1,contact[5]/np.repeat(mass,3))
    add(2*n,2*n+1,1.)
    add(2*n+1,linear,contact[6]/inertia); add(2*n+1,n+linear,contact[7]/inertia); add(2*n+1,2*n+1,contact[8]/inertia)
    add(2*n+2,linear,contact[9]); add(2*n+2,n+linear,contact[10]); add(2*n+2,2*n+1,contact[11])
    add(2*n+3,2*n+1,torque)
    r=np.concatenate(rows); c=np.concatenate(cols); v=np.concatenate(values); keep=v!=0.
    if pinned:
        fixed=np.array([offset+3*node+axis for offset in (0,n) for node in pinned for axis in range(3)])
        keep &= ~np.isin(r,fixed)
    return sparse.csc_matrix((v[keep],(r[keep],c[keep])),shape=(size,size))
