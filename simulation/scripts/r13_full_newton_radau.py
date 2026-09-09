"""Experimental three-stage Radau IIA with stage-specific Newton tangents.

This is not the accepted runtime. Unlike a common-tangent modified Newton
iteration, each collocation stage uses its own physical state Jacobian.
Step doubling estimates integration error. No force law or heat is altered.
"""
from types import SimpleNamespace
import time
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

root=np.sqrt(6.)
A=np.array([[(88-7*root)/360,(296-169*root)/1800,(-2+3*root)/225],
            [(296+169*root)/1800,(88+7*root)/360,(-2-3*root)/225],
            [(16-root)/36,(16+root)/36,1/9]])
C=np.array([(4-root)/10,(4+root)/10,1.])


def collocation(fun,jac,y,t,h,scale,statistics,max_iterations=20,banded=False):
    """Return owned stages, or reject without mutating the input."""
    n=len(y); eye=sparse.eye(n,format='csc')
    z=h*C[:,None]*fun(t,y)[None,:]
    def residual(candidate):
        f=np.array([fun(t+C[i]*h,y+candidate[i]) for i in range(3)])
        return candidate-h*(A@f)
    residual_value=residual(z)
    scaling=np.tile(scale,3); inv=sparse.diags(1/scaling); direct=sparse.diags(scaling)
    for iteration in range(max_iterations):
        derivatives=[jac(t+C[i]*h,y+z[i]) for i in range(3)]
        blocks=[[((eye if i==j else sparse.csc_matrix((n,n)))-h*A[i,j]*derivatives[j]) for j in range(3)] for i in range(3)]
        M=sparse.bmat(blocks,format='csc'); scaled=inv@M@direct
        if banded:
            from simulation.scripts.r13_bordered_radau import Factor
            factor=Factor(scaled.tocsc(),stages=3)
        else: factor=splu(scaled.tocsc())
        statistics['nlu']+=1
        correction=(scaling*factor.solve(-residual_value.ravel()/scaling)).reshape(3,n)
        if np.any(~np.isfinite(correction)): raise RuntimeError('Nonfinite full Newton correction')
        norm=float(np.max(abs(residual_value)/scale)); length=1.
        for _ in range(24):
            trial=z+length*correction; candidate=residual(trial)
            trial_norm=float(np.max(abs(candidate)/scale))
            if trial_norm<norm or trial_norm<.01: break
            length*=.5
        else: raise RuntimeError('Full Newton residual line search failed')
        z=trial; residual_value=candidate
        if trial_norm<.01 and np.max(abs(length*correction)/scale)<.01:
            statistics['newton_iterations']+=iteration+1
            return y[None,:]+z
    raise RuntimeError('Full Newton iteration budget exceeded')


def advance(model,y,start,duration,torque,rtol,atol,deadline=None,progress=None,banded=False):
    statistics={'nfev':0,'njev':0,'nlu':0,'newton_iterations':0,'rejections':0}
    def fun(t,state):
        if deadline is not None and time.perf_counter()>deadline: raise TimeoutError('Full Newton case wall-time budget exceeded')
        statistics['nfev']+=1; return model.rhs(t,state,torque)
    def jac(t,state): statistics['njev']+=1; return model.jac(t,state,torque)
    current=np.array(y,copy=True); t=start; end=start+duration; h=duration/4; ts=[t]; states=[current.copy()]
    attempts=0
    while t<end:
        attempts+=1
        if progress is not None: progress(dict(accepted_time=t,next_step=h,attempts=attempts,**statistics))
        if attempts>200000: raise RuntimeError('Full Newton adaptive attempt budget exceeded')
        h=min(h,end-t)
        if t+h==t or h<10*np.spacing(max(abs(t),1e-12)): raise RuntimeError('Full Newton step below clock resolution')
        scale=atol+rtol*abs(current)
        try:
            whole=collocation(fun,jac,current,t,h,scale,statistics,banded=banded)[-1]
            half=collocation(fun,jac,current,t,h/2,scale,statistics,banded=banded)[-1]
            fine=collocation(fun,jac,half,t+h/2,h/2,atol+rtol*abs(half),statistics,banded=banded)[-1]
            # Richardson divisor 2**5-1 for the fifth-order endpoint method.
            error=float(np.max(abs(fine-whole)/(31*(atol+rtol*np.maximum(abs(current),abs(fine))))))
        except RuntimeError:
            statistics['rejections']+=1; h*=.5; continue
        if not np.isfinite(error): raise RuntimeError('Nonfinite step-doubling error')
        if error>1.:
            statistics['rejections']+=1; h*=max(.1,.8*error**(-1/6)); continue
        ts.extend([t+h/2,t+h]); states.extend([half,fine]); t+=h; current=fine
        h*=min(2.,max(.5,.9*max(error,1e-12)**(-1/6)))
    solution=SimpleNamespace(t=np.array(ts),y=np.array(states).T,**statistics)
    return current.copy(),solution
