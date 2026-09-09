"""Author a balanced tension fixture by moving an endpoint, not changing rope.

Reference lengths/material mass remain fixed. This is static preparation,
not a runtime projection or a simulated loading history.
"""
import numpy as np
from scipy.linalg import solve_banded
from simulation.scripts import r13_penalty_jacobian_probe as g


def prepare(initial,reference,target,ea=2.5e6,stiffness=1e9,radius=.0325,force_tolerance=1e-7):
    x=np.array(initial,dtype=float,copy=True); rest=np.array(reference,dtype=float,copy=True)
    if x.ndim!=2 or x.shape[1]!=3 or len(x)<3 or rest.shape!=(len(x)-1,) or np.any(~np.isfinite(x)) or np.any(~np.isfinite(rest)) or np.any(rest<=0): raise ValueError('Invalid geometry/reference arrays')
    if any(isinstance(v,bool) or not np.isfinite(v) or v<=0 for v in (target,ea,stiffness,radius,force_tolerance)): raise ValueError('Positive finite target/material/solver parameters required')
    direction=x[-1]-x[-2]
    if np.linalg.norm(direction)<=1e-12: raise ValueError('Collapsed endpoint interval')
    direction/=np.linalg.norm(direction); base=x[-1].copy(); offset=0.; previous_offset=0.; history=[]
    if np.any(np.linalg.norm(np.diff(x,axis=0),axis=1)<=rest): raise ValueError('Preparation requires an initially taut fixture')
    contacts=np.flatnonzero(g.evaluate(x,rest,ea,stiffness,radius)[-1]>0)
    anchor=int(contacts[-1]+1) if len(contacts) else 0
    if anchor>=len(x)-1: raise ValueError('A free trailing lead is required')
    material_s=np.r_[0.,np.cumsum(rest)]
    fraction=np.maximum(material_s[1:-1]-material_s[anchor],0)/(material_s[-1]-material_s[anchor])
    for outer in range(20):
        for _ in range(40):
            trial=x.copy(); trial[1:-1]+=(offset-previous_offset)*fraction[:,None]*direction; trial[-1]=base+offset*direction
            if np.all(np.linalg.norm(np.diff(trial,axis=0),axis=1)>rest): x=trial; break
            offset=(offset+previous_offset)/2
        else: raise RuntimeError('Could not prepare a taut continuation predictor')
        previous_offset=offset
        for inner in range(80):
            force,axial,normal,*_=g.evaluate(x,rest,ea,stiffness,radius)
            residual=float(np.max(abs(force[1:-1])))
            if residual<force_tolerance: break
            matrix=-g.conservative(x,rest,ea,stiffness,radius)[:,3:-3].copy()
            delta=solve_banded((5,5),matrix,force[1:-1].ravel()).reshape(-1,3)
            for power in range(30):
                trial=x.copy(); trial[1:-1]+=delta*2.**(-power)
                if np.any(np.linalg.norm(np.diff(trial,axis=0),axis=1)<=rest): continue
                f,a,n,*_=g.evaluate(trial,rest,ea,stiffness,radius)
                if a+n<=axial+normal+1e-16 and np.linalg.norm(f[1:-1])<np.linalg.norm(force[1:-1]): x=trial; break
            else: raise RuntimeError(f'Equilibrium line search failed at free-force residual {residual:g} N')
        else: raise RuntimeError(f'Equilibrium iteration budget exceeded at residual {residual:g} N and outer iteration {outer}')
        reaction=-force[-1]; tension=float(np.linalg.norm(reaction)); error=tension-target
        history.append(dict(offset_m=offset,tail_reaction_N=tension,free_force_residual_N=residual,inner_iterations=inner))
        if abs(error)<1e-6:
            return x,rest,history
        if len(history)>1:
            prior=history[-2]; slope=(tension-prior['tail_reaction_N'])/(offset-prior['offset_m'])
            if not np.isfinite(slope) or slope<=0: raise RuntimeError('Invalid static load/displacement slope')
        else: slope=ea/np.sum(rest)
        offset-=error/slope
    raise RuntimeError('Target-load outer solve did not converge')
