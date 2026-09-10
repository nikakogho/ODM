"""Exact independent static clutch/brake constraints on the shared twin body."""
import numpy as np
from experiments import variational_ports as ports
from scripts import twin_winding as twin


class Sticking:
    def __init__(self,model,q,v,modes):
        if len(modes)!=2 or any(mode not in ('free','clutch','brake','both') for mode in modes):raise ValueError('Two known static modes')
        self.model=model;self.initial=np.array(q);self.modes=modes;removed=[];self.constraints=[]
        for i,mode in enumerate(modes):
            index=model.indices(i)
            if mode in ('clutch','both'):removed.append(index[-1]);self.constraints.append((i,'clutch'))
            if mode in ('brake','both'):removed.append(index[6]);self.constraints.append((i,'brake'))
        self.keep=np.array([i for i in range(model.size) if i not in removed]);self.q=np.array(q)[self.keep];self.v=np.array(v)[self.keep]
        if self.constraints and np.max(abs(self.incidence(q).T@v))>1e-10:raise ValueError('Unsynchronized static twin ports')

    def incidence(self,q):
        q=np.asarray(q)
        matrix=np.zeros((self.model.size,len(self.constraints)))
        for j,(i,kind) in enumerate(self.constraints):
            index=self.model.indices(i);matrix[index,j]=ports.incidence(self.model.component(i),q[index],kind)
        return matrix

    def expand(self,z):
        q=self.initial.astype(np.asarray(z).dtype).copy();q[self.keep]=z
        for i,mode in enumerate(self.modes):
            if mode not in ('clutch','both'):continue
            index=self.model.indices(i);m=self.model.component(i);length=q[index[6]];initial=self.initial[index[6]]
            r=ports.radius(m,length);r0=ports.radius(m,initial)
            q[index[-1]]=self.initial[index[-1]]+2*(length-initial)/(r+r0)
        return q

    def mapping(self,z):
        q=self.expand(z);p=np.eye(self.model.size)[:,self.keep]
        for i,mode in enumerate(self.modes):
            if mode!='clutch':continue
            index=self.model.indices(i);p[index[-1]]=p[index[6]]/ports.radius(self.model.component(i),q[index[6]])
        return p

    def response(self,z,u,acceleration,matrix):
        q=self.expand(z);p=self.mapping(z);v=p@u;bias=np.zeros(self.model.size)
        for i,mode in enumerate(self.modes):
            if mode!='clutch':continue
            index=self.model.indices(i);m=self.model.component(i);r=ports.radius(m,q[index[6]]);alpha=m.diameter**2/(4*m.width*m.packing)
            bias[index[-1]]=alpha*v[index[6]]**2/(2*r**3)
        acc=np.linalg.solve(p.T@matrix@p,p.T@matrix@(acceleration-bias));residual=matrix@(p@acc+bias-acceleration)
        if not self.constraints:return acc,{}
        g=self.incidence(q);reaction=np.linalg.lstsq(g,residual,rcond=None)[0]
        if np.max(abs(g@reaction-residual))>1e-7:raise RuntimeError('Twin static reaction residual')
        return acc,{key:float(value) for key,value in zip(self.constraints,reaction)}
