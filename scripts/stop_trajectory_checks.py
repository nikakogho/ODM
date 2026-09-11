"""Whole sampled-trajectory refinement, including transient differences."""
import numpy as np


LIMITS={'body_height':1e-4,'paid_length':1e-4,'body_vertical_speed':.005,'payout_speed':.005,'current':.5}


def compare(coarse,fine):
    arrays=[]
    for rows in (coarse,fine):
        if len(rows)<2:raise ValueError('At least two samples required')
        values=np.array([[x['time'],*[x[k] for k in LIMITS]] for x in rows],dtype=float)
        if not np.isfinite(values).all() or np.any(np.diff(values[:,0])<=0):raise ValueError('Finite strictly ordered samples required')
        arrays.append(values)
    a,b=arrays
    if b[0,0]>a[0,0]+1e-12 or abs(a[-1,0]-b[-1,0])>1e-12:raise ValueError('Fine trace must cover coarse observation window')
    errors={k:float(np.max(np.abs(a[:,i]-np.interp(a[:,0],b[:,0],b[:,i])))) for i,k in enumerate(LIMITS,1)}
    checks={k:errors[k]<LIMITS[k] for k in LIMITS}
    return dict(passed=all(checks.values()),checks=checks,max_errors=errors,limits=LIMITS,
        scope='Fine samples linearly interpolated onto coarse times; sampled trajectory comparison, not a continuous-time bound.')
