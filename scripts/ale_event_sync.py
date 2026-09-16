"""Bounded roundoff synchronization at a located event, not an impact model."""
import numpy as np
from scripts import carrier_material_port as carrier


def synchronize(m,physical,indices,*,maximum_slip=1e-8,maximum_work=1e-10):
    if not isinstance(indices,tuple) or not indices or len(set(indices))!=len(indices) or any(type(x) is not int or x not in (0,1) for x in indices):raise ValueError('Explicit unique event ports')
    if any(type(x) not in (int,float) or not np.isfinite(x) or x<=0 for x in (maximum_slip,maximum_work)):raise ValueError('Positive numerical synchronization bounds')
    y=np.asarray(physical,dtype=float).copy();q=y[:9];v=y[9:18];carrier.validate(m,q,v)
    radius=carrier.geometry(m,q[6])[0];g=np.zeros((9,2));g[6]=[-1/radius,1/radius];g[8,0]=1.;g=g[:,indices]
    slip=g.T@v
    if max(abs(slip))>maximum_slip:raise ValueError('Finite slipping motion requires resolved dynamics, not event projection')
    mass=carrier.mass(m,q);response=np.linalg.solve(mass,g);before=carrier.inventory(m,q,v);old_v=v.copy()
    correction=-response@np.linalg.solve(g.T@response,slip);v+=correction
    if 1 in indices:v[6]=0.
    if 0 in indices:v[8]=v[6]/radius
    after=carrier.inventory(m,q,v);dv=v-old_v
    # Stable quadratic energy difference includes the final algebraic
    # normalization, without subtracting large equal energy inventories.
    work=float(dv@mass@old_v+.5*dv@mass@dv)
    if abs(work)>maximum_work:raise ValueError('Event synchronization energy exceeds declared numerical bound')
    return y,dict(projection_work=float(work),maximum_initial_slip=float(max(abs(slip))),maximum_final_slip=float(max(abs(g.T@v))),linear_impulse=float(max(abs(after['momentum']-before['momentum']))),angular_impulse=float(max(abs(after['angular_momentum']-before['angular_momentum']))),scope='Numerical roundoff projection only; not physical clutch impact or heat')
