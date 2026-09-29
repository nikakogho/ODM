"""Compiled evaluation of the existing point-spring ports, unchanged laws."""
from functools import lru_cache
import numpy as np
from numba import njit
from experiments import variational_environment as e,variational_compiled as compiled,variational_winding as w

IDS={'world':0,'upper':1,'person':2,'hook':3}


@lru_cache(maxsize=128)
def parameters(springs):
    return np.array([[IDS[s.a.body],*s.a.position,IDS[s.b.body],*s.b.position,s.rest,s.stiffness,s.damping,
        {'both':0,'tension':1,'compression':-1}[s.mode]] for s in springs],dtype=float)


@lru_cache(maxsize=128)
def model_parameters(m):return compiled.parameters(m)


@njit(cache=False)
def point(m,q,v,body,offset):
    if body==0:return offset,np.zeros(3),np.zeros(3),np.zeros((3,3)),0
    if body==3:
        k=7+3*(m.cells-1)
        return q[k:k+3],v[k:k+3],np.zeros(3),np.zeros((3,3)),k
    k=0 if body==1 else m.size-8
    r,j=w.rotation(q[k+3:k+6]);arm=r@offset
    return q[k:k+3]+arm,v[k:k+3]+np.cross(j@v[k+3:k+6],arm),arm,j,k


@njit(cache=False)
def apply(force,body,k,arm,j,load):
    if body==0:return
    force[k:k+3]+=load
    if body!=3:force[k+3:k+6]+=j.T@np.cross(arm,load)


@njit(cache=False)
def kernel(m,q,v,springs):
    force=np.zeros(m.size);heat=0.;potential=0.
    for row in springs:
        ba=int(row[0]);bb=int(row[4]);rest=row[8];stiffness=row[9];damping=row[10];mode=int(row[11])
        a,va,arma,ja,ka=point(m,q,v,ba,row[1:4]);b,vb,armb,jb,kb=point(m,q,v,bb,row[5:8]);delta=b-a;relative=vb-va;distance=np.sqrt(delta@delta)
        if rest==0 and mode==0:
            load=stiffness*delta+damping*relative
            apply(force,ba,ka,arma,ja,load);apply(force,bb,kb,armb,jb,-load)
            heat+=damping*(relative@relative);potential+=.5*stiffness*(delta@delta)
            continue
        if distance<1e-12:
            if rest or damping:raise ValueError('Coincident axial spring endpoints have undefined direction')
            continue
        normal=delta/distance;extension=distance-rest;rate=normal@relative
        active=mode==0 or (extension>0 if mode==1 else extension<0)
        if not active:continue
        elastic=stiffness*extension;load=elastic+damping*rate
        if mode==1:load=max(0.,load)
        if mode==-1:load=min(0.,load)
        apply(force,ba,ka,arma,ja,load*normal);apply(force,bb,kb,armb,jb,-load*normal)
        heat+=(load-elastic)*rate;potential+=.5*stiffness*extension**2
    return force,heat,potential


def evaluate(m,q,v,springs):
    if not springs:return np.zeros(m.size),0.,0.
    if np.iscomplexobj(q) or np.iscomplexobj(v):raise ValueError('Real point-spring state required')
    if any(p.body=='person' for s in springs for p in (s.a,s.b)) and not m.person_mass:raise ValueError('Person attachment requires separate person body')
    if any(p.body=='lower' for s in springs for p in (s.a,s.b)):
        force=np.zeros(m.size);heat=0.;potential=0.
        for s in springs:
            f,h,u=s.evaluate(m,q,v);force+=f;heat+=h;potential+=u
        return force,heat,potential
    return kernel(model_parameters(m),np.asarray(q,dtype=float),np.asarray(v,dtype=float),parameters(springs))
