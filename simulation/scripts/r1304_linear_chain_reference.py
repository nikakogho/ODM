"""Independent exact linear taut-chain dynamics, with the first node fixed."""
import numpy as np
from scipy.linalg import expm


def system(rest,mass,ea):
    rest=np.asarray(rest,dtype=float); mass=np.asarray(mass,dtype=float)
    if rest.ndim!=1 or len(rest)<1 or mass.shape!=rest.shape or np.any(~np.isfinite(rest)) or np.any(~np.isfinite(mass)) or np.any(rest<=0) or np.any(mass<=0) or not np.isfinite(ea) or ea<=0:
        raise ValueError('Positive finite lengths, free-node masses and stiffness required')
    n=len(rest); B=np.eye(n)
    for i in range(1,n): B[i,i-1]=-1.
    K=B.T@np.diag(ea/rest)@B
    A=np.block([[np.zeros((n,n)),np.eye(n)],[-K/mass[:,None],np.zeros((n,n))]])
    return A,K


def propagator(rest,mass,ea,duration):
    if not np.isfinite(duration) or duration<0: raise ValueError('Nonnegative finite duration required')
    A,_=system(rest,mass,ea)
    return expm(A*duration)
