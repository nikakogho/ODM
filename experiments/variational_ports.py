"""Generalized internal friction impulses and exact sticking-coordinate maps."""
import numpy as np
from . import variational_winding as w


def radius(m,length):
    alpha=m.diameter**2/(4*m.width*m.packing)
    return np.sqrt(m.core_radius**2+alpha*(m.total_length-length))


def incidence(m,q,kind):
    g=np.zeros(m.size);g[6]=1/radius(m,q[6])
    if kind=='clutch':g=-g;g[-1]=1.
    elif kind!='brake':raise ValueError('Known internal friction port required')
    return g


def impulse(m,q,v,kind,capacity,dt):
    w.validate(m,q,v)
    if type(capacity) not in (int,float) or not np.isfinite(capacity) or capacity<0 or type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Finite passive capacity and positive timestep')
    if capacity==0:return np.asarray(v).copy(),0.,False
    g=incidence(m,q,kind);response=np.linalg.solve(w.mass(m,q),g);relative=float(g@v);mobility=float(g@response)
    amount=float(np.clip(-relative/mobility,-capacity*dt,capacity*dt))
    newv=v+response*amount;heat=-amount*relative-.5*amount*amount*mobility
    return newv,max(0.,heat),abs(amount)<capacity*dt


class Sticking:
    """Holonomic elimination avoids static friction creep and duplicate rotors."""
    def __init__(self,m,q,v,*,clutch=False,brake=False,fixed=()):
        w.validate(m,q,v)
        if not isinstance(fixed,tuple) or any(type(i) is not int or not 0<=i<m.size for i in fixed) or len(set(fixed))!=len(fixed):raise ValueError('Unique explicit fixed coordinate indices')
        if any(i in (6,m.size-2,m.size-1) for i in fixed):raise ValueError('Material and drive coordinates require their actual ports, not guide locks')
        if any(v[i]!=0 for i in fixed):raise ValueError('Fixed guide cannot silently erase velocity')
        if not clutch and not brake and not fixed:raise ValueError('At least one sticking port or guide required')
        self.fixed=fixed
        self.m=m;self.reference=np.array(q);self.clutch=clutch;self.brake=brake
        self.kinds=tuple(k for k,on in (('clutch',clutch),('brake',brake)) if on)
        for kind in self.kinds:
            if abs(incidence(m,q,kind)@v)>1e-10:raise ValueError('Impulse synchronization required before sticking')
        excluded=({m.size-1} if clutch else set())|({6} if brake else set())|set(fixed)
        self.active=np.array([i for i in range(m.size) if i not in excluded]);self.size=len(self.active)
        self.q=np.array(q)[self.active];self.v=np.array(v)[self.active]

    def expand(self,z):
        q=self.reference.astype(np.result_type(z,float));q[self.active]=z
        if self.clutch:
            # Algebraic difference avoids subtracting nearly equal wound radii.
            q[-1]=self.reference[-1]+2*(q[6]-self.reference[6])/(radius(self.m,self.reference[6])+radius(self.m,q[6]))
        return q

    def mapping(self,z):
        q=self.expand(z);p=np.eye(self.m.size,dtype=np.result_type(z,float))[:,self.active]
        if self.clutch and not self.brake:p[-1,np.flatnonzero(self.active==6)[0]]=1/radius(self.m,q[6])
        return p

    def mass(self,z):
        p=self.mapping(z);return p.T@w.mass(self.m,self.expand(z))@p

    def evaluate(self,z,u,force=None):
        q=self.expand(z);p=self.mapping(z);v=p@u;w.validate(self.m,q,v)
        f=np.zeros(self.m.size) if force is None else np.asarray(force)
        matrix=self.mass(z);dm=np.empty((self.size,self.size,self.size));du=np.empty(self.size);eps=1e-25
        for i in range(self.size):
            zz=np.asarray(z,dtype=complex);zz[i]+=1j*eps
            dm[:,:,i]=self.mass(zz).imag/eps;du[i]=w.potential(self.m,self.expand(zz)).imag/eps
        mdot=np.einsum('ijk,k->ij',dm,u);grad=.5*np.einsum('i,ijk,j->k',u,dm,u)
        acceleration=np.linalg.solve(matrix,p.T@f-du+grad-mdot@u)
        return acceleration

    def reactions(self,z,u,force=None):
        q=self.expand(z);p=self.mapping(z);v=p@u;acc=p@self.evaluate(z,u,force)
        if self.clutch and not self.brake:
            r=radius(self.m,q[6]);alpha=self.m.diameter**2/(4*self.m.width*self.m.packing)
            acc[-1]+=alpha/(2*r**3)*v[6]**2
        full=w.evaluate(self.m,q,v,force);residual=full['mass']@(acc-full['acceleration'])
        g=np.array([incidence(self.m,q,k) for k in self.kinds]+[np.eye(self.m.size)[i] for i in self.fixed])
        reaction=np.linalg.lstsq(g.T,residual,rcond=None)[0]
        if np.linalg.norm(g.T@reaction-residual)>1e-7:raise ValueError('Sticking reaction residual')
        return dict(zip(self.kinds,map(float,reaction)))

    def response(self,z,u,force=None,backend='reference'):
        """Equivalent constrained projection; old reduced derivatives remain an oracle."""
        q=self.expand(z);p=self.mapping(z);v=p@u
        if backend=='compiled':
            from . import variational_compiled as compiled
            w.validate(self.m,q,v);f=np.zeros(self.m.size) if force is None else np.asarray(force,dtype=float)
            free,matrix=compiled.evaluate_raw(compiled.parameters(self.m),q,v,f)
        elif backend=='reference':
            row=w.evaluate(self.m,q,v,force);free=row['acceleration'];matrix=row['mass']
        else:raise ValueError('Known numerical backend required')
        bias=np.zeros(self.m.size)
        if self.clutch and not self.brake:
            r=radius(self.m,q[6]);alpha=self.m.diameter**2/(4*self.m.width*self.m.packing);bias[-1]=alpha/(2*r**3)*v[6]**2
        global_locks=all(not 7<=i<7+3*self.m.cells for i in self.fixed)
        if backend=='compiled' and self.m.cells>=16 and self.fixed and global_locks:
            # Exact low-rank constraint projection avoids another large dense
            # factorization when only bodies/ports are fixed. Cable-node guide
            # locks retain the general reduced solve below.
            from scripts.n09_constraint_solve import project
            constraints=np.array([incidence(self.m,q,k) for k in self.kinds]+[np.eye(self.m.size)[i] for i in self.fixed])
            full,_=project(matrix,free,constraints,bias,self.m.cells)
            acceleration=(full-bias)[self.active]
        elif backend=='compiled' and self.m.cells>=8 and not self.fixed:
            from scripts.arrow_mass_solve import kernel as arrow_solve
            columns=np.column_stack([incidence(self.m,q,k) for k in self.kinds]);response=arrow_solve(matrix,columns,self.m.cells)
            loads=np.linalg.solve(columns.T@response,columns.T@(bias-free))
            acceleration=(free+response@loads)[self.active]
        else:acceleration=np.linalg.solve(p.T@matrix@p,p.T@matrix@(free-bias))
        residual=matrix@(p@acceleration+bias-free)
        g=np.array([incidence(self.m,q,k) for k in self.kinds]+[np.eye(self.m.size)[i] for i in self.fixed]);reaction=np.linalg.lstsq(g.T,residual,rcond=None)[0]
        if np.linalg.norm(g.T@reaction-residual)>1e-7:raise ValueError('Projected reaction residual')
        return acceleration,dict(zip(self.kinds,map(float,reaction)))

    def step(self,z,u,dt,force=None):
        if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive timestep')
        def rhs(y):return np.concatenate((y[self.size:],self.evaluate(y[:self.size],y[self.size:],force)))
        y=np.concatenate((z,u));a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c)
        result=y+dt*(a+2*b+2*c+d)/6
        return result[:self.size],result[self.size:]
