"""Frozen-time exact-lock tangent, not a global stability certificate.

Passive ledger coordinates are excluded. Cable closure invariants and neutral
coordinates remain; their near-zero eigenvalues must not be called instability.
Electrical states and the continuous controller remain in the operator.
"""
import numpy as np
from scripts import rotating_locked_core as core


def operator(model, state, evaluate, command, time):
    y=np.asarray(state,dtype=float).copy();m=model.base.drive.mechanical
    if y.shape!=(model.size,) or not np.all(np.isfinite(y)) or m.fixed_hook is not None:
        raise ValueError('Complete finite free-terminal receiver state')
    lock=core.static.Sticking(m.carrier,y[:9],y[9:18],clutch=True,brake=False)
    n=len(lock.q);origin=np.r_[lock.q,lock.v,y[18:]]
    heat=np.r_[np.arange(model.base.drive_size-9,model.base.drive_size),model.base.size-1,model.size-1]
    excluded=set(2*n+heat-18);active=np.array([i for i in range(len(origin)) if i not in excluded])
    def rhs(change):
        change=np.asarray(change,dtype=float)
        if change.shape!=(len(active),) or not np.all(np.isfinite(change)):raise ValueError('Finite active increment')
        z=origin.copy();z[active]+=change
        q=lock.expand(z[:n]);v=lock.mapping(z[:n])@z[n:2*n]
        whole=np.r_[q,v,z[2*n:]]
        dy,_=evaluate(model,whole,command(float(time),whole.copy()))
        acc,_,_=lock.response(z[:n],z[n:2*n],dy[9:18],core.static.c.mass(m.carrier,q))
        return np.r_[z[n:2*n],acc,dy[18:]][active]
    return rhs,origin[active].copy()


def jacobian(rhs, origin, relative_step=1e-6):
    if not np.isfinite(relative_step) or not 1e-8<=relative_step<=1e-3:raise ValueError('Bounded finite-difference step')
    origin=np.asarray(origin,dtype=float)
    if origin.ndim!=1 or not len(origin) or not np.all(np.isfinite(origin)):raise ValueError('Finite vector')
    out=np.empty((len(origin),len(origin)))
    for j,value in enumerate(origin):
        delta=np.zeros_like(origin);h=relative_step*max(1.,abs(value));delta[j]=h
        out[:,j]=(rhs(delta)-rhs(-delta))/(2*h)
    if not np.all(np.isfinite(out)):raise ValueError('Finite tangent required')
    return out
