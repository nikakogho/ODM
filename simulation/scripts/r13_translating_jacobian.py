"""Local colored blocks with separately reconstructed global reaction rows."""
from types import SimpleNamespace
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import lsmr
from simulation.scripts.r13_monolithic_jacobian import structure
from simulation.scripts.r13_bordered_radau import Factor


def jacobian(fun,z,mass,pinned,body_inverse,radius,inertia,relative_step=1e-7):
    count=len(mass); n=3*count; rows,cols,groups=structure(count); data=np.zeros(len(rows)); borders=np.zeros((4,2*n))
    steps=relative_step*(1+abs(z)); node=np.arange(2*n)//3%count
    colors=(np.arange(2*n)//n)*9+(np.arange(2*n)%3)*3+node%3
    for group in range(18):
        selected=np.flatnonzero(colors==group)
        if not len(selected): continue
        plus=z.copy(); minus=z.copy(); plus[selected]+=steps[selected]; minus[selected]-=steps[selected]
        high=fun(plus); low=fun(minus); difference=high[0]-low[0]; mask=groups==group
        data[mask]=difference[rows[mask]]/(2*steps[cols[mask]])
        raw_difference=high[9]-low[9]; angular_difference=high[10]-low[10]
        for column in selected:
            index=(column%n)//3; component=column%3; kind=column//n; denominator=2*steps[column]
            start=max(0,index-1); stop=min(count,index+2)
            body=-body_inverse*np.sum(mass[start:stop,None]*raw_difference[start:stop],axis=0)/denominator
            if kind==0 and not pinned[index]: body[component]+=body_inverse*mass[index]
            borders[[0,2,3],column]=body
            borders[1,column]=radius/inertia*np.sum(angular_difference[max(0,index-1):min(count,index+1)])/denominator
    # Every true global coordinate has its own perturbation. It is never put
    # in a spatial color, even if some entries happen to be zero in this state.
    global_columns=np.zeros((2*n+4,4))
    for index in range(4):
        column=2*n+index; plus=z.copy(); minus=z.copy(); plus[column]+=steps[column]; minus[column]-=steps[column]
        global_columns[:,index]=(fun(plus)[0]-fun(minus)[0])/(2*steps[column])
    rr=np.r_[rows,np.repeat(np.arange(2*n,2*n+4),2*n),np.tile(np.arange(2*n+4),4)]
    cc=np.r_[cols,np.tile(np.arange(2*n),4),np.repeat(np.arange(2*n,2*n+4),2*n+4)]
    values=np.r_[data,borders.ravel(),global_columns.T.ravel()]
    result=sparse.csc_matrix((values,(rr,cc)),shape=(2*n+4,2*n+4)); result.eliminate_zeros(); return result


def solve(fun,initial,mass,pinned,body_inverse,radius,inertia,tolerance):
    z=initial.copy(); residual=fun(z)[0]
    for iteration in range(60):
        if np.max(abs(residual))<=tolerance: return SimpleNamespace(x=z,message='Certified common carrier root')
        J=jacobian(fun,z,mass,pinned,body_inverse,radius,inertia)
        try: correction=Factor(J).solve(-residual)
        except (np.linalg.LinAlgError,ValueError): correction=lsmr(J,-residual,atol=1e-12,btol=1e-12,maxiter=2000)[0]
        if np.any(~np.isfinite(correction)): raise RuntimeError('Nonfinite carrier Newton correction')
        old=np.linalg.norm(residual)
        for power in range(30):
            candidate=z+2.**(-power)*correction; value=fun(candidate)[0]
            if np.linalg.norm(value)<old or np.max(abs(value))<=tolerance:
                z=candidate; residual=value; break
        else: raise RuntimeError('Carrier Newton line search failed')
    raise RuntimeError('Carrier Newton iteration budget exceeded')
