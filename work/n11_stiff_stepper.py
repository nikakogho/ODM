"""Two-stage, second-order, L-stable SDIRK for the bounded local reference.

The stability function is (1+(1-2g)z)/(1-g*z)^2, g=1-1/sqrt(2).
Its high-frequency decay is numerical, not physical structural damping.
Actual trajectory acceptance still requires energy and step-refinement gates.
"""
import numpy as np
from scipy.linalg import lu_factor,lu_solve


class Stepper:
    def __init__(self,ode,A,h):
        self.ode=ode;self.A=A;self.h=h;self.g=1-1/np.sqrt(2)
        self.LU=lu_factor(np.eye(len(A))-self.g*h*A);self.evaluations=0;self.subdivisions=0

    def stage(self,base):
        z=base.copy()
        for i in range(12):
            f=self.ode.rhs(0.,z);self.evaluations+=1
            if not np.isfinite(f).all():raise RuntimeError('Nonfinite SDIRK RHS; no state accepted')
            delta=lu_solve(self.LU,-(z-base-self.h*self.g*f));z+=delta
            if not np.isfinite(z).all():raise RuntimeError('Nonfinite SDIRK iterate; no state accepted')
            if max(abs(delta))<1e-10:return z,i+1
        return None,12

    def advance(self,y,depth=0):
        if not np.isfinite(y).all():raise RuntimeError('Nonfinite SDIRK input; no state accepted')
        first,i=self.stage(y)
        if first is not None:
            # The stage equation supplies h*f without an extra RHS evaluation.
            base=y+(1-self.g)/self.g*(first-y);last,j=self.stage(base)
            if last is not None:return last,max(i,j)
        if depth>=8:raise RuntimeError('SDIRK iteration/subdivision limit; no state accepted')
        child=Stepper(self.ode,self.A,self.h/2);mid,i=child.advance(y,depth+1);end,j=child.advance(mid,depth+1)
        self.evaluations+=child.evaluations;self.subdivisions+=1+child.subdivisions
        return end,max(i,j)
