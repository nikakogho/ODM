"""Exact clutch/brake coordinate elimination for the nine-coordinate carrier.

Does not project arbitrary slipping states into lock. The caller must resolve
the event first. This map supplies the constrained mass response, not a solver.
"""
import numpy as np
from scripts import carrier_material_port as c


class Sticking:
    def __init__(self,m,q,v,*,clutch=False,brake=False):
        c.validate(m,q,v)
        if any(type(x) is not bool for x in (clutch,brake)) or not (clutch or brake):raise ValueError('Explicit nonempty sticking ports')
        self.m=m;self.reference=np.array(q,dtype=float);self.clutch=clutch;self.brake=brake
        self.kinds=tuple(k for k,on in (('clutch',clutch),('brake',brake)) if on)
        for k in self.kinds:
            if abs(self.incidence(q,k)@v)>1e-10:raise ValueError('Event synchronization required before lock')
        excluded=({8} if clutch else set())|({6} if brake else set())
        self.active=np.array([i for i in range(9) if i not in excluded]);self.q=np.array(q)[self.active];self.v=np.array(v)[self.active]

    def radius(self,q):return c.geometry(self.m,q[6])[0]

    def incidence(self,q,kind):
        p=np.zeros(9);p[6]=1/self.radius(q)
        if kind=='clutch':p=-p;p[8]=1.
        elif kind!='brake':raise ValueError('Known port required')
        return p

    def expand(self,z):
        if np.shape(z)!=(len(self.active),) or not np.all(np.isfinite(z)):raise ValueError('Complete finite reduced position')
        q=self.reference.astype(np.result_type(z,float));q[self.active]=z
        if self.clutch:q[8]=self.reference[8]+2*(q[6]-self.reference[6])/(self.radius(self.reference)+self.radius(q))
        return q

    def mapping(self,z):
        q=self.expand(z);p=np.eye(9,dtype=np.result_type(z,float))[:,self.active]
        if self.clutch and not self.brake:p[8,np.flatnonzero(self.active==6)[0]]=1/self.radius(q)
        return p

    def response(self,z,u,free,matrix):
        if np.shape(u)!=(len(self.active),) or np.shape(free)!=(9,) or np.shape(matrix)!=(9,9) or not np.all(np.isfinite(np.r_[u,free,np.asarray(matrix).ravel()])):raise ValueError('Complete finite mechanical response')
        if not np.allclose(matrix,matrix.T,rtol=1e-12,atol=1e-12):raise ValueError('Symmetric physical inertia')
        np.linalg.cholesky(matrix)
        q=self.expand(z);p=self.mapping(z);v=p@u;bias=np.zeros(9)
        if self.clutch and not self.brake:
            alpha=self.m.diameter**2/(4*self.m.width*self.m.packing);bias[8]=alpha*v[6]**2/(2*self.radius(q)**3)
        acc=np.linalg.solve(p.T@matrix@p,p.T@matrix@(free-bias));full=p@acc+bias
        residual=matrix@(full-free);incidence=np.column_stack([self.incidence(q,k) for k in self.kinds]);loads=np.linalg.lstsq(incidence,residual,rcond=None)[0]
        if np.max(abs(incidence@loads-residual))>1e-8:raise ValueError('Unresolved constrained reaction')
        return acc,full,dict(zip(self.kinds,map(float,loads)))
