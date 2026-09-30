"""Opt-in per-stage Newton fallback for the existing SciPy Radau method.

Only invoked when SciPy's simplified (one frozen Jacobian) iteration fails.
The same collocation equations, step/error controller and physical RHS remain.
Single-thread process-local hook: nested use is rejected and restoration is
guaranteed. This is an experimental numerical candidate, not default runtime.
"""
import numpy as np
from scipy.integrate._ivp import radau


# Integrate the Lagrange basis at SciPy's actual collocation abscissae.
C=radau.C
A=np.column_stack((C,C*C/2,C*C*C/3))@np.linalg.inv(np.column_stack((np.ones(3),C,C*C)))


def full_newton(fun,jac,t,y,h,Z,scale,tol,*,maximum_iterations=8,on_domain_reject=None):
    Z=np.array(Z,copy=True);n=len(y);identity=np.eye(3*n);last=None
    def residual(z):
        f=np.array([fun(t+h*C[i],y+z[i]) for i in range(3)])
        return z-h*A@f,f
    try:R,F=residual(Z)
    except ValueError as error:
        if str(error)!='Projected reaction residual':raise
        if on_domain_reject is not None:on_domain_reject()
        Z=np.zeros_like(Z);R,F=residual(Z)
    measure=radau.norm(R/scale)
    for iteration in range(maximum_iterations):
        if measure<=tol:return True,iteration+1,Z,0. if last is None else min(.9,measure/max(last,1e-300))
        blocks=[jac(t+h*C[i],y+Z[i],F[i]) for i in range(3)]
        if any(np.shape(J)!=(n,n) or not np.isfinite(J).all() for J in blocks):raise ValueError('Finite full stage Jacobians required')
        matrix=identity.copy()
        for i in range(3):
            for j in range(3):matrix[i*n:(i+1)*n,j*n:(j+1)*n]-=h*A[i,j]*blocks[j]
        change=np.linalg.solve(matrix,-R.ravel()).reshape(3,n);accepted=False
        for power in range(7):
            trial=Z+change*2.**(-power)
            try:RR,FF=residual(trial)
            except ValueError as error:
                if str(error)!='Projected reaction residual':raise
                if on_domain_reject is not None:on_domain_reject()
                continue
            candidate=radau.norm(RR/scale)
            if candidate<measure or candidate<=tol:
                last=measure;Z,R,F,measure=trial,RR,FF,candidate;accepted=True;break
        if not accepted:return False,iteration+1,Z,None
    return measure<=tol,maximum_iterations,Z,(min(.9,measure/max(last,1e-300)) if measure<=tol and last is not None else None)


class FullNewtonRadau(radau.Radau):
    """Retain ordinary simplified Newton first, use full stage blocks on failure."""
    busy=False
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if self.jac is None:raise ValueError('Explicit callable Jacobian required for per-stage fallback')
        self.fallback_calls=0;self.fallback_successes=0;self.domain_rejections=0;self.fallback_iterations=0

    def _step_impl(self):
        if FullNewtonRadau.busy:raise RuntimeError('Nested Radau hook unsupported')
        original=radau.solve_collocation_system
        def rejected_domain():self.domain_rejections+=1
        def solve(fun,t,y,h,Z0,scale,tol,*linear):
            try:result=original(fun,t,y,h,Z0,scale,tol,*linear)
            except ValueError as error:
                if str(error)!='Projected reaction residual':raise
                rejected_domain();result=(False,1,Z0,None)
            if result[0]:return result
            self.fallback_calls+=1
            fallback=full_newton(fun,self.jac,t,y,h,result[2],scale,tol,on_domain_reject=rejected_domain)
            self.fallback_iterations+=fallback[1]
            if fallback[0]:self.fallback_successes+=1
            # Report the actual iteration effort to SciPy's safety formula;
            # longer fallback iterations therefore reduce its next-step factor.
            return fallback
        FullNewtonRadau.busy=True;radau.solve_collocation_system=solve
        try:return super()._step_impl()
        finally:radau.solve_collocation_system=original;FullNewtonRadau.busy=False
