"""Opt-in Newton warm start, not a new physical law or integration method.

Each fresh Radau interval may start with the previous numerical Jacobian.
Subsequent Jacobian requests ALWAYS evaluate the current derivative. Radau's
ordinary Newton/convergence/error tests and the outer energy audit stay intact.
The caller owns the scope token and must clear it at topology/model changes.
This helper is diagnostic-only until matched common-runtime tests qualify it.
"""
import numpy as np


class Cache:
    def __init__(self):
        self.matrix=None
        self.scope=None
        self.fresh=0
        self.reused=0
        self.invalidated=0

    def clear(self):
        self.matrix=None
        self.scope=None
        self.invalidated+=1

    def solve(self,solver,scope,fun,t_span,y0,**kwargs):
        if kwargs.get('method')!='Radau' or not callable(kwargs.get('jac')):
            raise ValueError('Explicit callable-Jacobian Radau required')
        y0=np.asarray(y0)
        if y0.ndim!=1 or not np.all(np.isfinite(y0)):
            raise ValueError('Finite one-dimensional state required')
        if scope is None:raise ValueError('Explicit model/topology scope token required')
        derivative=kwargs['jac'];first=True
        if scope!=self.scope:
            self.clear();self.scope=scope
        if self.matrix is not None and self.matrix.shape!=(len(y0),len(y0)):
            raise ValueError('Cached derivative dimension changed within scope')

        def jac(t,y):
            nonlocal first
            if first and self.matrix is not None:
                first=False;self.reused+=1
                return self.matrix.copy()
            first=False
            matrix=np.asarray(derivative(t,y),dtype=float)
            if matrix.shape!=(len(y0),len(y0)) or not np.all(np.isfinite(matrix)):
                raise ValueError('Finite square current Jacobian required')
            self.fresh+=1;self.matrix=matrix.copy()
            return matrix

        try:
            result=solver(fun,t_span,y0,**{**kwargs,'jac':jac})
        except BaseException:
            self.clear();raise
        if not result.success or any(len(v) for v in (result.t_events or [])):
            self.clear()
        return result

    def counts(self):
        return dict(fresh=self.fresh,reused=self.reused,invalidated=self.invalidated)
